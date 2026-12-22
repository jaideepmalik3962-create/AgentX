"""Deterministic, source-grounded tool orchestration for AgentX offline mode."""
from __future__ import annotations

import ast
import operator
import re
from datetime import datetime, timezone
from typing import Any

from services.document_summarizer import DocumentSummarizer
from services.study_workspace import StudyWorkspace


class SafeCalculator:
    """Evaluate basic arithmetic without eval() or arbitrary Python execution."""
    _OPS = {
        ast.Add: operator.add, ast.Sub: operator.sub,
        ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }
    _UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}

    @classmethod
    def calculate(cls, expression: str) -> float:
        if not isinstance(expression, str) or not expression.strip():
            raise ValueError("Enter an arithmetic expression.")
        if len(expression) > 120:
            raise ValueError("Expression is too long.")
        try:
            tree = ast.parse(expression, mode="eval")
            result = cls._node(tree.body)
        except (SyntaxError, ZeroDivisionError, OverflowError) as exc:
            raise ValueError("That arithmetic expression could not be calculated.") from exc
        if not isinstance(result, (int, float)) or abs(result) > 1e100:
            raise ValueError("The result is outside the supported range.")
        return result

    @classmethod
    def _node(cls, node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.UnaryOp) and type(node.op) in cls._UNARY:
            return cls._UNARY[type(node.op)](cls._node(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in cls._OPS:
            left, right = cls._node(node.left), cls._node(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 10:
                raise ValueError("Exponent is too large.")
            return cls._OPS[type(node.op)](left, right)
        raise ValueError("Only basic arithmetic expressions are supported.")


class AgentOrchestrator:
    """Recognise common student intents and route them to local AgentX tools."""

    def __init__(self, document_engine):
        self.document_engine = document_engine

    @staticmethod
    def _activity(tool: str, detail: str, status: str = "completed"):
        return {"tool": tool, "status": status, "details": detail,
                "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds")}

    @staticmethod
    def _history_context(prompt: str, history: list[dict] | None) -> str:
        text = (prompt or "").strip()
        if len(text.split()) <= 5 and re.search(r"\b(it|that|this|above|same topic)\b", text, re.I):
            previous = next((m.get("content", "") for m in reversed(history or [])
                             if m.get("role") == "user" and m.get("content", "").strip()), "")
            if previous:
                return f"{text} Context from the previous request: {previous}"
        return text

    def run(self, prompt: str, history: list[dict] | None = None) -> dict[str, Any]:
        query = self._history_context(prompt, history)
        lowered = query.lower()
        activities, sections = [], []

        # Multi-step request: build a study pack and include a document summary.
        wants_summary = any(x in lowered for x in ("summarise", "summarize", "summary"))
        wants_study = any(x in lowered for x in ("flashcard", "practice question", "revision pack", "study pack"))
        if wants_summary and wants_study:
            summary = DocumentSummarizer.summarise(self.document_engine)
            pack = StudyWorkspace.build_pack(query, self.document_engine, top_k=8)
            sections.append("## Document summary\n" + summary["summary"])
            sections.append("## Study pack\n" + "\n".join(f"- {p}" for p in pack["key_points"]))
            activities.extend([
                self._activity("document_summariser", "Summarised indexed PDF content."),
                self._activity("study_workspace", "Built key points and revision material."),
            ])
            sources = self._merge_sources(summary.get("sources", []), pack.get("sources", []))
            return self._result("multi_step_study_workflow", "\n\n".join(sections), sources, activities)

        if wants_summary:
            name = self._document_name(query)
            summary = DocumentSummarizer.summarise(self.document_engine, document_name=name)
            sections = ["## Summary\n" + summary["summary"]]
            if summary.get("takeaways"):
                sections.append("## Key takeaways\n" + "\n".join(f"- {x}" for x in summary["takeaways"]))
            activities.append(self._activity("document_summariser", "Created an evidence-grounded summary."))
            return self._result("summarise_document", "\n\n".join(sections), summary.get("sources", []), activities)

        if wants_study:
            topic = re.sub(r"\b(make|create|generate|give me|flashcards?|practice questions?|revision pack|study pack|for|about)\b", " ", query, flags=re.I)
            topic = re.sub(r"\s+", " ", topic).strip(" ?.,") or query
            pack = StudyWorkspace.build_pack(topic, self.document_engine, top_k=8)
            sections = ["## Key points\n" + "\n".join(f"- {x}" for x in pack["key_points"])]
            if pack["flashcards"]:
                sections.append("## Flashcards\n" + "\n".join(
                    f"**Q:** {x['question']}\n\n**A:** {x['answer']} ({x['document']}, page {x['page']})"
                    for x in pack["flashcards"]))
            activities.append(self._activity("study_workspace", f"Created a revision pack for {topic}."))
            return self._result("study_pack", "\n\n".join(sections), pack.get("sources", []), activities)

        expression = self._extract_expression(prompt)
        if expression and (re.search(r"\b(calculate|solve|compute|what is)\b", lowered) or re.fullmatch(r"[\d\s()+*/%.^-]+", prompt.strip())):
            value = SafeCalculator.calculate(expression)
            formatted = f"{value:g}" if isinstance(value, float) else str(value)
            activities.append(self._activity("calculator", f"Evaluated {expression}."))
            return self._result("calculation", f"**Result:** {expression} = **{formatted}**", [], activities)

        # Default student/document question path searches across all PDFs.
        if not getattr(self.document_engine, "chunks", []):
            answer = ("I can calculate expressions, but document-based questions need at least one indexed PDF. "
                      "Upload study material in Document Intelligence, then ask me to search, explain, or summarise it.")
            return self._result("no_documents", answer, [], [self._activity("document_search", "No indexed PDFs are available.", "skipped")])

        results = self.document_engine.search(query, top_k=6)
        if not results:
            answer = "I couldn't find a sufficiently relevant passage in your indexed PDFs. Try using the exact topic or terminology from your notes."
            return self._result("document_search", answer, [], [self._activity("document_search", "No relevant passages were retrieved.", "skipped")])

        passages, sources, seen = [], [], set()
        for item in results:
            text = re.sub(r"\s+", " ", item.get("text", "")).strip()
            if text and text not in seen:
                seen.add(text)
                passages.append(text)
            source = {"document": item.get("source", "Unknown document"), "page": item.get("page", "?")}
            if source not in sources:
                sources.append(source)
        answer = "## Relevant information from your documents\n\n" + "\n\n".join(f"- {p}" for p in passages[:6])
        answer += "\n\n*These are retrieved passages, not a generated explanation. Check the cited pages for context.*"
        return self._result("document_search", answer, sources,
                            [self._activity("document_search", f"Retrieved {len(passages)} relevant passage(s).")])

    def _document_name(self, query: str):
        names = [d.get("filename", "") for d in getattr(self.document_engine, "documents", [])]
        lowered = query.lower()
        return next((name for name in names if name.lower() in lowered), None)

    @staticmethod
    def _extract_expression(prompt: str):
        text = prompt.strip()
        text = re.sub(r"^(please\s+)?(calculate|compute|solve|what is)\s*", "", text, flags=re.I)
        text = re.sub(r"\?+$", "", text).strip()
        return text if re.fullmatch(r"[\d\s()+*/%.^-]+", text) else None

    @staticmethod
    def _merge_sources(*groups):
        out = []
        for group in groups:
            for item in group:
                if item not in out:
                    out.append(item)
        return out

    @staticmethod
    def _result(intent, answer, sources, activities):
        if sources:
            answer += "\n\n## Sources\n" + "\n".join(
                f"- {x['document']} — page {x['page']}" for x in sources)
        return {"intent": intent, "answer": answer, "sources": sources, "activities": activities}
