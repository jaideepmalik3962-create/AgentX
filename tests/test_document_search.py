import pytest

from tools.document_search import (
    DocumentChunk,
    DocumentProcessingError,
    PDFDocumentProcessor,
    BM25Retriever,
    DocumentSearchEngine,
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
            chunk_index=0,
        ),
        DocumentChunk(
            text="Photosynthesis is a biological process.",
            source="biology.pdf",
            page_number=2,
            chunk_index=0,
        ),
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
            chunk_index=0,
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
            "notes.txt",
        )


def test_invalid_pdf_content():

    processor = PDFDocumentProcessor()

    with pytest.raises(DocumentProcessingError):

        processor.process(
            b"This is not a PDF",
            "notes.pdf",
        )


# ==========================================
# DOCUMENT INTELLIGENCE 2.0 TESTS
# ==========================================


def test_retrieval_reports_matched_terms():

    chunks = [
        DocumentChunk(
            text="Python is a popular programming language.",
            source="python.pdf",
            page_number=1,
            chunk_index=0,
        )
    ]

    retriever = BM25Retriever(chunks)

    results = retriever.search("Python programming")

    assert "python" in results[0]["matched_terms"]

    assert "programming" in results[0]["matched_terms"]


def test_retrieval_reports_match_ratio():

    chunks = [
        DocumentChunk(
            text="Python is a programming language.",
            source="python.pdf",
            page_number=1,
            chunk_index=0,
        )
    ]

    retriever = BM25Retriever(chunks)

    results = retriever.search("Python programming language")

    assert results[0]["match_ratio"] == 1.0


def test_exact_phrase_receives_ranking_bonus():

    chunks = [
        DocumentChunk(
            text="Python programming is useful.",
            source="python.pdf",
            page_number=1,
            chunk_index=0,
        ),
        DocumentChunk(
            text="Programming is useful. Python is popular.",
            source="other.pdf",
            page_number=2,
            chunk_index=0,
        ),
    ]

    retriever = BM25Retriever(chunks)

    results = retriever.search("Python programming")

    assert results[0]["source"] == "python.pdf"


def test_top_k_limits_results():

    chunks = [
        DocumentChunk(
            text="Python programming language.",
            source="one.pdf",
            page_number=1,
            chunk_index=0,
        ),
        DocumentChunk(
            text="Python programming tutorial.",
            source="two.pdf",
            page_number=2,
            chunk_index=0,
        ),
        DocumentChunk(
            text="Python programming examples.",
            source="three.pdf",
            page_number=3,
            chunk_index=0,
        ),
    ]

    retriever = BM25Retriever(chunks)

    results = retriever.search(
        "Python programming",
        top_k=2,
    )

    assert len(results) == 2


def test_invalid_top_k():

    retriever = BM25Retriever([])

    assert retriever.search("Python", top_k=0) == []

    assert retriever.search("Python", top_k=-1) == []

    assert retriever.search("Python", top_k=True) == []


def test_query_without_searchable_words():

    retriever = BM25Retriever([])

    assert retriever.search("!!! ???") == []


def test_result_contains_chunk_index():

    chunks = [
        DocumentChunk(
            text="Digital electronics and logic gates.",
            source="electronics.pdf",
            page_number=4,
            chunk_index=2,
        )
    ]

    retriever = BM25Retriever(chunks)

    results = retriever.search("logic gates")

    assert results[0]["chunk_index"] == 2


def test_multiple_documents_can_be_searched():

    engine = DocumentSearchEngine()

    engine.chunks = [
        DocumentChunk(
            text="Mathematics includes matrices and determinants.",
            source="maths.pdf",
            page_number=1,
            chunk_index=0,
        ),
        DocumentChunk(
            text="Physics includes electricity and magnetism.",
            source="physics.pdf",
            page_number=2,
            chunk_index=0,
        ),
    ]

    engine.retriever = BM25Retriever(engine.chunks)

    results = engine.search("electricity magnetism")

    assert results[0]["source"] == "physics.pdf"# ==========================================
# PERSISTENT DOCUMENT STORAGE TESTS
# ==========================================

def test_persistent_document_survives_engine_restart(tmp_path, monkeypatch):
    from tools.document_search import DocumentChunk, PDFDocumentProcessor

    def fake_process(self, file_bytes, filename):
        return [DocumentChunk(
            text="Persistent storage keeps study documents available.",
            source=filename,
            page_number=1,
            chunk_index=0,
        )]

    monkeypatch.setattr(PDFDocumentProcessor, "process", fake_process)
    storage = tmp_path / "documents"
    engine = DocumentSearchEngine(storage_dir=storage)
    result = engine.add_pdf(b"%PDF-1.4 sample bytes", "notes.pdf")

    assert result["success"] is True
    assert result["duplicate"] is False
    assert len(engine.documents) == 1
    assert list(storage.glob("*.pdf"))

    restored = DocumentSearchEngine(storage_dir=storage)
    assert len(restored.documents) == 1
    assert restored.documents[0]["filename"] == "notes.pdf"
    assert restored.search("persistent study documents")


def test_persistent_storage_detects_duplicate_upload(tmp_path, monkeypatch):
    from tools.document_search import DocumentChunk, PDFDocumentProcessor

    monkeypatch.setattr(
        PDFDocumentProcessor,
        "process",
        lambda self, data, name: [DocumentChunk(
            "duplicate document content", name, 1, 0
        )],
    )
    engine = DocumentSearchEngine(storage_dir=tmp_path)
    engine.add_pdf(b"%PDF-1.4 same bytes", "same.pdf")
    result = engine.add_pdf(b"%PDF-1.4 same bytes", "renamed.pdf")

    assert result["duplicate"] is True
    assert len(engine.documents) == 1
    assert len(engine.chunks) == 1


def test_delete_persistent_document_removes_file_and_index(tmp_path, monkeypatch):
    from tools.document_search import DocumentChunk, PDFDocumentProcessor

    monkeypatch.setattr(
        PDFDocumentProcessor,
        "process",
        lambda self, data, name: [DocumentChunk(
            "delete me searchable content", name, 1, 0
        )],
    )
    engine = DocumentSearchEngine(storage_dir=tmp_path)
    engine.add_pdf(b"%PDF-1.4 delete bytes", "delete.pdf")
    record = engine.documents[0]
    stored_path = tmp_path / record["stored_name"]

    assert engine.delete_document(record["sha256"]) is True
    assert not stored_path.exists()
    assert engine.documents == []
    assert engine.chunks == []
    assert engine.search("searchable content") == []


def test_delete_unknown_document_returns_false(tmp_path):
    engine = DocumentSearchEngine(storage_dir=tmp_path)
    assert engine.delete_document("missing-hash") is False


def test_clear_removes_all_persisted_documents(tmp_path, monkeypatch):
    from tools.document_search import DocumentChunk, PDFDocumentProcessor

    monkeypatch.setattr(
        PDFDocumentProcessor,
        "process",
        lambda self, data, name: [DocumentChunk(
            "clear all stored content", name, 1, 0
        )],
    )
    engine = DocumentSearchEngine(storage_dir=tmp_path)
    engine.add_pdf(b"%PDF-1.4 clear bytes", "clear.pdf")
    engine.clear()

    assert engine.documents == []
    assert engine.chunks == []
    assert not list(tmp_path.glob("*.pdf"))
    assert DocumentSearchEngine(storage_dir=tmp_path).documents == []


def test_corrupt_manifest_is_recovered_as_empty_index(tmp_path):
    (tmp_path / "manifest.json").write_text("{broken json", encoding="utf-8")
    engine = DocumentSearchEngine(storage_dir=tmp_path)

    assert engine.documents == []
    assert engine.chunks == []
    assert (tmp_path / "manifest.json").read_text(encoding="utf-8") == "[]"


def test_missing_saved_pdf_is_skipped_on_restore(tmp_path):
    (tmp_path / "manifest.json").write_text(
        '[{"filename":"gone.pdf","sha256":"abc","stored_name":"gone.pdf"}]',
        encoding="utf-8",
    )
    engine = DocumentSearchEngine(storage_dir=tmp_path)

    assert engine.documents == []
    assert engine.chunks == []
