import pytest
from types import SimpleNamespace

from services.agent_orchestrator import AgentOrchestrator, SafeCalculator


class FakeEngine:
    def __init__(self):
        self.chunks = [
            SimpleNamespace(source="Physics.pdf", page_number=2,
                            text="Newton's second law states that force equals mass multiplied by acceleration. F = ma."),
            SimpleNamespace(source="Maths.pdf", page_number=4,
                            text="A matrix is a rectangular arrangement of numbers in rows and columns."),
        ]
        self.documents = [{"filename": "Physics.pdf"}, {"filename": "Maths.pdf"}]

    def search(self, query, top_k=6):
        q = query.lower()
        matches = [c for c in self.chunks if any(w in c.text.lower() for w in q.split() if len(w) > 3)]
        return [{"text": c.text, "source": c.source, "page": c.page_number, "score": 1.0}
                for c in matches[:top_k]]


def test_safe_calculator_basic_expression():
    assert SafeCalculator.calculate("(12 + 8) * 3") == 60


def test_safe_calculator_rejects_python_code():
    with pytest.raises(ValueError):
        SafeCalculator.calculate("__import__('os').system('echo bad')")


def test_calculation_intent_routes_to_calculator():
    result = AgentOrchestrator(FakeEngine()).run("calculate 24 / 3 + 2")
    assert result["intent"] == "calculation"
    assert "10" in result["answer"]
    assert result["activities"][0]["tool"] == "calculator"


def test_document_question_returns_citations():
    result = AgentOrchestrator(FakeEngine()).run("Explain Newton force law")
    assert result["intent"] == "document_search"
    assert {x["document"] for x in result["sources"]} == {"Physics.pdf"}
    assert result["sources"][0]["page"] == 2


def test_empty_document_engine_gives_helpful_message():
    engine = FakeEngine()
    engine.chunks = []
    result = AgentOrchestrator(engine).run("Explain photosynthesis")
    assert result["intent"] == "no_documents"
    assert "Upload" in result["answer"]


def test_follow_up_uses_previous_user_context():
    result = AgentOrchestrator(FakeEngine()).run(
        "explain that more", history=[{"role": "user", "content": "Newton force law"}]
    )
    assert result["intent"] == "document_search"
    assert result["sources"]
