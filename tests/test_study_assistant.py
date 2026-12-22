import pytest

from services.study_assistant import StudyAssistant


class MockResponse:

    def __init__(self, content):
        self.content = content


class MockModel:

    def invoke(self, prompt):

        return MockResponse(
            "This is a generated study response."
        )


def test_study_assistant_initialization():

    assistant = StudyAssistant(MockModel())

    assert assistant.model is not None


def test_missing_model():

    with pytest.raises(ValueError):
        StudyAssistant(None)


def test_valid_task():

    assistant = StudyAssistant(MockModel())

    prompt = assistant.build_prompt(
        task="Topic Explanation",
        topic="Artificial Intelligence",
    )

    assert "Artificial Intelligence" in prompt


def test_invalid_task():

    assistant = StudyAssistant(MockModel())

    with pytest.raises(ValueError):

        assistant.build_prompt(
            task="Invalid Task",
            topic="Physics",
        )


def test_empty_topic():

    assistant = StudyAssistant(MockModel())

    with pytest.raises(ValueError):

        assistant.build_prompt(
            task="Topic Explanation",
            topic="",
        )


def test_generate_response():

    assistant = StudyAssistant(MockModel())

    response = assistant.generate_response(
        task="Revision Notes",
        topic="Digital Electronics",
    )

    assert response == "This is a generated study response."


def test_all_tasks_available():

    assert len(StudyAssistant.VALID_TASKS) == 5

    # ==========================================
# DOCUMENT QUESTION ANSWERING TESTS
# ==========================================


class MockDocumentEngine:

    def __init__(self, results):
        self.results = results
        self.last_query = None

    def search(self, query, top_k=5):

        self.last_query = query

        return self.results[:top_k]


class TrackingMockModel:

    def __init__(self):
        self.last_prompt = None

    def invoke(self, prompt):

        self.last_prompt = prompt

        return MockResponse(
            "Boolean Algebra is used in digital circuits."
        )


def test_document_question_answering():

    model = TrackingMockModel()

    assistant = StudyAssistant(model)

    engine = MockDocumentEngine([
        {
            "text": "Boolean algebra is used in digital electronics.",
            "source": "digital_electronics.pdf",
            "page": 12,
            "score": 1.45,
        }
    ])

    result = assistant.answer_from_documents(
        question="Explain Boolean Algebra.",
        document_engine=engine,
    )

    assert "Boolean Algebra" in result["answer"]

    assert result["sources"][0]["document"] == (
        "digital_electronics.pdf"
    )

    assert result["sources"][0]["page"] == 12


def test_document_question_uses_search():

    model = TrackingMockModel()

    assistant = StudyAssistant(model)

    engine = MockDocumentEngine([])

    assistant.answer_from_documents(
        question="Explain logic gates.",
        document_engine=engine,
    )

    assert engine.last_query == "Explain logic gates."


def test_document_question_no_results():

    assistant = StudyAssistant(TrackingMockModel())

    engine = MockDocumentEngine([])

    result = assistant.answer_from_documents(
        question="Explain quantum physics.",
        document_engine=engine,
    )

    assert result["sources"] == []

    assert "couldn't find" in result["answer"]


def test_document_question_empty_input():

    assistant = StudyAssistant(TrackingMockModel())

    engine = MockDocumentEngine([])

    with pytest.raises(ValueError):

        assistant.answer_from_documents(
            question="",
            document_engine=engine,
        )


def test_document_question_invalid_top_k():

    assistant = StudyAssistant(TrackingMockModel())

    engine = MockDocumentEngine([])

    with pytest.raises(ValueError):

        assistant.answer_from_documents(
            question="Explain logic gates.",
            document_engine=engine,
            top_k=0,
        )


def test_document_question_prompt_contains_sources():

    model = TrackingMockModel()

    assistant = StudyAssistant(model)

    engine = MockDocumentEngine([
        {
            "text": "Logic gates perform Boolean operations.",
            "source": "DE_notes.pdf",
            "page": 8,
            "score": 1.2,
        }
    ])

    assistant.answer_from_documents(
        question="What are logic gates?",
        document_engine=engine,
    )

    assert "DE_notes.pdf" in model.last_prompt

    assert "Page: 8" in model.last_prompt


def test_document_question_multiple_sources():

    assistant = StudyAssistant(TrackingMockModel())

    engine = MockDocumentEngine([
        {
            "text": "First document information.",
            "source": "notes1.pdf",
            "page": 2,
            "score": 1.2,
        },
        {
            "text": "Second document information.",
            "source": "notes2.pdf",
            "page": 5,
            "score": 1.1,
        },
    ])

    result = assistant.answer_from_documents(
        question="Explain the topic.",
        document_engine=engine,
    )

    assert len(result["sources"]) == 2

    # ==========================================
# SMART STUDY NOTES — OFFLINE TESTS
# ==========================================


def test_offline_notes_generation():

    engine = MockDocumentEngine([
        {
            "text": (
                "Boolean algebra is defined as a mathematical "
                "system used in digital logic circuits. "
                "It helps simplify complex logical expressions."
            ),
            "source": "digital_electronics.pdf",
            "page": 12,
            "score": 1.5,
        }
    ])

    result = StudyAssistant.generate_offline_notes(
        topic="Boolean Algebra",
        document_engine=engine,
    )

    assert "Study Notes: Boolean Algebra" in result["notes"]
    assert "Definitions" in result["notes"]
    assert "Important Points" in result["notes"]
    assert "Formulas and Relationships" in result["notes"]


def test_offline_notes_empty_topic():

    engine = MockDocumentEngine([])

    with pytest.raises(ValueError):

        StudyAssistant.generate_offline_notes(
            topic="",
            document_engine=engine,
        )


def test_offline_notes_no_results():

    engine = MockDocumentEngine([])

    result = StudyAssistant.generate_offline_notes(
        topic="Quantum Physics",
        document_engine=engine,
    )

    assert result["sources"] == []
    assert "No relevant information" in result["notes"]


def test_offline_notes_source_references():

    engine = MockDocumentEngine([
        {
            "text": (
                "Boolean algebra is defined as a mathematical "
                "system used in digital electronics."
            ),
            "source": "DE_notes.pdf",
            "page": 8,
            "score": 1.4,
        }
    ])

    result = StudyAssistant.generate_offline_notes(
        topic="Boolean Algebra",
        document_engine=engine,
    )

    assert len(result["sources"]) == 1
    assert result["sources"][0]["document"] == "DE_notes.pdf"
    assert result["sources"][0]["page"] == 8


def test_offline_notes_remove_duplicate_sentences():

    sentence = (
        "Boolean algebra is defined as a mathematical "
        "system used in digital electronics."
    )

    engine = MockDocumentEngine([
        {
            "text": f"{sentence} {sentence}",
            "source": "DE_notes.pdf",
            "page": 8,
            "score": 1.4,
        }
    ])

    result = StudyAssistant.generate_offline_notes(
        topic="Boolean Algebra",
        document_engine=engine,
    )

    assert result["notes"].count(sentence) == 1