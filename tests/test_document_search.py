import pytest

from tools.document_search import (
    DocumentChunk,
    DocumentProcessingError,
    PDFDocumentProcessor,
    BM25Retriever
)


def test_chunking_creates_multiple_chunks():

    processor = PDFDocumentProcessor()

    text = " ".join(
        [f"word{i}" for i in range(250)]
    )

    chunks = processor._chunk_text(text)

    assert len(chunks) > 1


def test_chunking_preserves_overlap():

    processor = PDFDocumentProcessor()

    text = " ".join(
        [f"word{i}" for i in range(250)]
    )

    chunks = processor._chunk_text(text)

    first_words = set(chunks[0].split())
    second_words = set(chunks[1].split())

    assert len(first_words & second_words) == 40


def test_retrieval_finds_relevant_document():

    chunks = [
        DocumentChunk(
            text="Python is a programming language.",
            source="python.pdf",
            page_number=1,
            chunk_index=0
        ),
        DocumentChunk(
            text="Photosynthesis is a biological process.",
            source="biology.pdf",
            page_number=2,
            chunk_index=0
        )
    ]

    retriever = BM25Retriever(chunks)

    results = retriever.search("Python programming")

    assert len(results) > 0

    assert results[0]["source"] == "python.pdf"


def test_retrieval_returns_page_reference():

    chunks = [
        DocumentChunk(
            text="Digital electronics uses logic gates.",
            source="electronics.pdf",
            page_number=5,
            chunk_index=0
        )
    ]

    retriever = BM25Retriever(chunks)

    results = retriever.search("logic gates")

    assert results[0]["page"] == 5


def test_empty_query_returns_no_results():

    retriever = BM25Retriever([])

    assert retriever.search("") == []


def test_invalid_pdf_extension():

    processor = PDFDocumentProcessor()

    with pytest.raises(DocumentProcessingError):

        processor.process(
            b"some content",
            "notes.txt"
        )


def test_invalid_pdf_content():

    processor = PDFDocumentProcessor()

    with pytest.raises(DocumentProcessingError):

        processor.process(
            b"This is not a PDF",
            "notes.pdf"
        )