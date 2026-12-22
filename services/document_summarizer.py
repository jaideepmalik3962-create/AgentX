"""Offline, evidence-grounded PDF summarisation for AgentX."""
import re
from collections import Counter


class DocumentSummarizer:
    """Create structured summaries from indexed PDF chunks without an LLM."""

    SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9])")
    DEFINITION = re.compile(
        r"(?:\b[A-Z][\w -]{1,55}\s+(?:is|are|refers to|means)\b|\bdefined as\b)",
        re.IGNORECASE,
    )
    FORMULA = re.compile(r"(?:[=<>≤≥+*/^]|\b[A-Za-z]\s*=)\s*|\b\w+\s*=\s*\w+", re.UNICODE)

    @staticmethod
    def _clean_sentences(text):
        text = re.sub(r"\s+", " ", text or "").strip()
        return [s.strip(" -•\t") for s in re.split(r"(?<=[.!?])\s+", text)
                if len(s.strip()) >= 20]

    @staticmethod
    def _terms(text):
        return re.findall(r"[a-zA-Z][a-zA-Z0-9]{2,}", text.lower())

    @classmethod
    def _rank_sentences(cls, sentences, limit):
        if not sentences:
            return []
        frequencies = Counter(cls._terms(" ".join(sentences)))
        scored = []
        for index, sentence in enumerate(sentences):
            words = cls._terms(sentence)
            if not words:
                continue
            score = sum(frequencies[word] for word in set(words)) / (len(words) ** 0.5)
            # Slightly favour informative, moderate-length sentences.
            score *= min(len(words), 32) / max(len(words), 12)
            scored.append((score, index, sentence))
        selected = sorted(scored, key=lambda item: (-item[0], item[1]))[:limit]
        return [item[2] for item in sorted(selected, key=lambda item: item[1])]

    @classmethod
    def summarise(cls, document_engine, document_name=None, summary_sentences=8):
        """Return summary, takeaways, definitions, formulas and source refs."""
        if not isinstance(summary_sentences, int) or not 3 <= summary_sentences <= 20:
            raise ValueError("summary_sentences must be between 3 and 20")
        chunks = list(getattr(document_engine, "chunks", []))
        if document_name:
            chunks = [c for c in chunks if c.source == document_name]
        if not chunks:
            return {
                "document": document_name or "All documents",
                "summary": "No readable content was found for the selected document(s).",
                "takeaways": [], "definitions": [], "formulas": [], "sources": [],
            }

        # Preserve source/page metadata and avoid duplicate overlap sentences.
        records, seen = [], set()
        for chunk in chunks:
            for sentence in cls._clean_sentences(chunk.text):
                key = re.sub(r"\W+", " ", sentence.lower()).strip()
                if key and key not in seen:
                    seen.add(key)
                    records.append({"text": sentence, "document": chunk.source,
                                    "page": chunk.page_number})

        ranked = cls._rank_sentences([r["text"] for r in records], summary_sentences)
        summary_keys = set(ranked)
        summary_records = [r for r in records if r["text"] in summary_keys]

        takeaway_records = cls._rank_sentences([r["text"] for r in records], min(6, summary_sentences))
        definitions = [r for r in records if cls.DEFINITION.search(r["text"])][:12]
        formulas = [r for r in records if cls.FORMULA.search(r["text"])
                    and re.search(r"\d|[=+*/^<>≤≥]", r["text"])][:12]

        source_records = summary_records or records[:summary_sentences]
        sources, source_seen = [], set()
        for item in source_records + definitions + formulas:
            key = (item["document"], item["page"])
            if key not in source_seen:
                source_seen.add(key)
                sources.append({"document": key[0], "page": key[1]})

        label = document_name or "All indexed documents"
        return {
            "document": label,
            "summary": "\n\n".join(ranked) if ranked else "Not enough readable text to create a summary.",
            "takeaways": takeaway_records,
            "definitions": [{"text": r["text"], "document": r["document"], "page": r["page"]}
                            for r in definitions],
            "formulas": [{"text": r["text"], "document": r["document"], "page": r["page"]}
                         for r in formulas],
            "sources": sources,
        }

    @staticmethod
    def to_markdown(result):
        lines = [f"# AgentX Document Summary: {result['document']}", "", "## Summary", "",
                 result["summary"], "", "## Key Takeaways", ""]
        lines.extend([f"- {item}" for item in result.get("takeaways", [])] or ["- No takeaways extracted."])
        lines += ["", "## Important Definitions", ""]
        lines.extend([f"- {x['text']} *( {x['document']}, page {x['page']} )*"
                      for x in result.get("definitions", [])] or ["- No clear definitions detected."])
        lines += ["", "## Formulas and Relationships", ""]
        lines.extend([f"- {x['text']} *( {x['document']}, page {x['page']} )*"
                      for x in result.get("formulas", [])] or ["- No clear formulas detected."])
        lines += ["", "## Sources", ""]
        lines.extend([f"- {x['document']} — page {x['page']}" for x in result.get("sources", [])]
                      or ["- No source references available."])
        return "\n".join(lines)
