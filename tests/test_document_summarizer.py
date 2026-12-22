from types import SimpleNamespace
import pytest

from services.document_summarizer import DocumentSummarizer


def make_engine():
    chunks = [
        SimpleNamespace(
            text=(
                "Boolean algebra is a mathematical system used in digital logic. "
                "A logic gate is an electronic circuit that performs a Boolean operation. "
                "The AND gate produces one only when all inputs are one. "
                "The output equation is Y = A.B. "
                "Digital circuits use binary values to represent information."
            ),
            source="digital_electronics.pdf", page_number=3,
        ),
        SimpleNamespace(
            text=(
                "A matrix is a rectangular arrangement of numbers in rows and columns. "
                "Matrices are used to solve systems of linear equations. "
                "The determinant is calculated from a square matrix."
            ),
            source="mathematics.pdf", page_number=7,
        ),
    ]
    return SimpleNamespace(chunks=chunks)


def test_summary_includes_key_content_and_sources():
    result = DocumentSummarizer.summarise(make_engine(), summary_sentences=5)
    assert "Boolean algebra" in result["summary"]
    assert result["takeaways"]
    assert {item["document"] for item in result["sources"]} == {
        "digital_electronics.pdf", "mathematics.pdf"
    }


def test_can_summarise_one_selected_document():
    result = DocumentSummarizer.summarise(
        make_engine(), document_name="mathematics.pdf", summary_sentences=3
    )
    assert result["document"] == "mathematics.pdf"
    assert result["sources"]
    assert all(x["document"] == "mathematics.pdf" for x in result["sources"])
    assert "matrix" in result["summary"].lower()


def test_extracts_definitions_and_formula_candidates():
    result = DocumentSummarizer.summarise(make_engine())
    assert any("Boolean algebra" in x["text"] for x in result["definitions"])
    assert any("Y = A.B" in x["text"] for x in result["formulas"])


def test_empty_engine_returns_clear_message():
    result = DocumentSummarizer.summarise(SimpleNamespace(chunks=[]))
    assert "No readable content" in result["summary"]
    assert result["sources"] == []


def test_invalid_summary_length_is_rejected():
    with pytest.raises(ValueError):
        DocumentSummarizer.summarise(make_engine(), summary_sentences=2)


def test_markdown_export_contains_sections_and_citations():
    result = DocumentSummarizer.summarise(make_engine())
    markdown = DocumentSummarizer.to_markdown(result)
    assert "## Key Takeaways" in markdown
    assert "## Important Definitions" in markdown
    assert "## Formulas and Relationships" in markdown
    assert "digital_electronics.pdf" in markdown
