"""
AgentX Document Intelligence 2.0

Responsibilities:
1. Validate uploaded PDF documents.
2. Extract text from PDF pages.
3. Divide extracted text into overlapping chunks.
4. Retrieve relevant chunks using improved BM25 ranking.
5. Provide source references and matched search terms.
"""

import re
import math
import hashlib
import json
import os
import uuid

from io import BytesIO
from pathlib import Path
from dataclasses import dataclass
from collections import Counter

from pypdf import PdfReader


class DocumentProcessingError(Exception):
    """Raised when document processing fails."""


@dataclass(frozen=True)
class DocumentChunk:
    """Represents a searchable section of a document."""

    text: str
    source: str
    page_number: int
    chunk_index: int


class PDFDocumentProcessor:
    """Extract and divide PDF documents into searchable chunks."""

    MAX_FILE_SIZE = 15 * 1024 * 1024
    MAX_PAGES = 150

    CHUNK_SIZE = 180
    CHUNK_OVERLAP = 40

    def process(self, file_bytes: bytes, filename: str):
        """Validate a PDF and extract its text into chunks."""

        if not isinstance(filename, str) or not filename.lower().endswith(".pdf"):
            raise DocumentProcessingError(
                "Only PDF documents are supported."
            )

        if not isinstance(file_bytes, bytes) or not file_bytes:
            raise DocumentProcessingError(
                "The uploaded document is empty."
            )

        if len(file_bytes) > self.MAX_FILE_SIZE:
            raise DocumentProcessingError(
                "Document exceeds the 15 MB size limit."
            )

        if b"%PDF-" not in file_bytes[:1024]:
            raise DocumentProcessingError(
                "The uploaded file is not a valid PDF."
            )

        try:

            reader = PdfReader(
                BytesIO(file_bytes),
                strict=False,
            )

            if reader.is_encrypted:
                raise DocumentProcessingError(
                    "Password-protected PDFs are not supported."
                )

            if len(reader.pages) > self.MAX_PAGES:
                raise DocumentProcessingError(
                    "Document exceeds the 150-page limit."
                )

            chunks = []

            source = Path(filename).name

            for page_index, page in enumerate(reader.pages):

                text = page.extract_text() or ""

                if not text.strip():
                    continue

                # Normalise excessive whitespace.
                text = re.sub(r"\s+", " ", text).strip()

                page_chunks = self._chunk_text(text)

                for chunk_index, chunk_text in enumerate(page_chunks):

                    chunks.append(
                        DocumentChunk(
                            text=chunk_text,
                            source=source,
                            page_number=page_index + 1,
                            chunk_index=chunk_index,
                        )
                    )

            if not chunks:

                raise DocumentProcessingError(
                    "No readable text found. The PDF may contain "
                    "scanned images instead of selectable text."
                )

            return chunks

        except DocumentProcessingError:
            raise

        except Exception as error:

            raise DocumentProcessingError(
                "Unable to process this PDF document."
            ) from error

    def _chunk_text(self, text: str):
        """Split text into overlapping word-based chunks."""

        words = text.split()

        if not words:
            return []

        step = self.CHUNK_SIZE - self.CHUNK_OVERLAP

        chunks = []

        for start in range(0, len(words), step):

            end = start + self.CHUNK_SIZE

            chunk = " ".join(words[start:end])

            if chunk:
                chunks.append(chunk)

            if end >= len(words):
                break

        return chunks


class BM25Retriever:
    """
    Improved BM25 document retrieval.

    Improvements:
    - Precomputed term frequencies.
    - Query coverage scoring.
    - Exact phrase matching bonus.
    - Matched-term reporting.
    - Deterministic result ordering.
    """

    def __init__(self, chunks):

        self.chunks = list(chunks)

        self.documents = [
            self._tokenize(chunk.text)
            for chunk in self.chunks
        ]

        self.document_count = len(self.documents)

        self.average_length = (
            sum(len(doc) for doc in self.documents)
            / self.document_count
            if self.document_count else 0
        )

        self.document_frequency = Counter()

        self.term_frequencies = []

        for document in self.documents:

            frequencies = Counter(document)

            self.term_frequencies.append(frequencies)

            self.document_frequency.update(set(document))

        self.k1 = 1.5
        self.b = 0.75

        # Precompute IDF values.
        self.idf = {}

        for term, frequency in self.document_frequency.items():

            self.idf[term] = math.log(
                1 + (
                    self.document_count - frequency + 0.5
                ) / (
                    frequency + 0.5
                )
            )

    @staticmethod
    def _tokenize(text: str):
        """Convert text into lowercase searchable terms."""

        if not isinstance(text, str):
            return []

        return re.findall(
            r"\w+",
            text.lower(),
            flags=re.UNICODE,
        )

    def search(self, query: str, top_k: int = 5):
        """Return the most relevant document chunks."""

        if not isinstance(query, str) or not query.strip():
            return []

        if (
            not isinstance(top_k, int)
            or isinstance(top_k, bool)
            or top_k <= 0
        ):
            return []

        if not self.documents:
            return []

        query_tokens = self._tokenize(query)

        query_terms = set(query_tokens)

        if not query_terms:
            return []

        scores = []

        for index, document in enumerate(self.documents):

            frequencies = self.term_frequencies[index]

            document_length = len(document)

            if document_length == 0:
                continue

            bm25_score = 0.0

            matched_terms = []

            for term in sorted(query_terms):

                term_frequency = frequencies[term]

                if term_frequency == 0:
                    continue

                matched_terms.append(term)

                denominator = term_frequency + self.k1 * (
                    1 - self.b
                    + self.b * document_length
                    / self.average_length
                )

                bm25_score += (
                    self.idf[term]
                    * term_frequency
                    * (self.k1 + 1)
                    / denominator
                )

            if not matched_terms:
                continue

            # Calculate how much of the query matched.
            coverage = len(matched_terms) / len(query_terms)

            # Reward chunks matching more query terms.
            coverage_bonus = 1 + (0.15 * coverage)

            # Small bonus for exact phrase matches.
            phrase_bonus = (
                0.20
                if query.strip().lower() in
                self.chunks[index].text.lower()
                else 0.0
            )

            final_score = (
                bm25_score * coverage_bonus
                + phrase_bonus
            )

            scores.append(
                (
                    final_score,
                    index,
                    matched_terms,
                    coverage,
                )
            )

        # Highest score first; preserve original order on ties.
        scores.sort(
            key=lambda item: (-item[0], item[1])
        )

        results = []

        for score, index, matched_terms, coverage in scores[:top_k]:

            chunk = self.chunks[index]

            results.append(
                {
                    "text": chunk.text,
                    "source": chunk.source,
                    "page": chunk.page_number,
                    "chunk_index": chunk.chunk_index,
                    "score": round(score, 4),
                    "matched_terms": matched_terms,
                    "match_ratio": round(coverage, 2),
                }
            )

        return results


class DocumentSearchEngine:
    """High-level PDF search engine with optional persistent file storage.

    When storage_dir is supplied, original PDFs and a JSON manifest are
    stored on disk. Documents are re-indexed from their saved PDFs at startup.
    """

    MANIFEST_NAME = "manifest.json"

    def __init__(self, storage_dir=None):
        self.processor = PDFDocumentProcessor()
        self.chunks = []
        self.retriever = None
        self.storage_dir = Path(storage_dir) if storage_dir else None
        self.documents = []

        if self.storage_dir is not None:
            self.storage_dir.mkdir(parents=True, exist_ok=True)
            self._load_saved_documents()

    def _manifest_path(self):
        return self.storage_dir / self.MANIFEST_NAME

    def _read_manifest(self):
        path = self._manifest_path()
        if not path.exists():
            return []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (OSError, json.JSONDecodeError):
            return []

    def _write_manifest(self):
        if self.storage_dir is None:
            return
        path = self._manifest_path()
        temporary = path.with_suffix(".json.tmp")
        temporary.write_text(
            json.dumps(self.documents, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        os.replace(temporary, path)

    def _load_saved_documents(self):
        """Restore valid saved PDFs and rebuild the BM25 index."""
        restored = []
        for item in self._read_manifest():
            if not isinstance(item, dict):
                continue
            stored_name = item.get("stored_name")
            original_name = item.get("filename")
            expected_hash = item.get("sha256")
            if not all(isinstance(v, str) and v for v in
                       (stored_name, original_name, expected_hash)):
                continue

            pdf_path = self.storage_dir / stored_name
            # Only allow a simple filename inside the storage directory.
            if Path(stored_name).name != stored_name or not pdf_path.is_file():
                continue
            try:
                file_bytes = pdf_path.read_bytes()
                actual_hash = hashlib.sha256(file_bytes).hexdigest()
                if actual_hash != expected_hash:
                    continue
                chunks = self.processor.process(file_bytes, original_name)
            except (OSError, DocumentProcessingError):
                continue

            self.chunks.extend(chunks)
            restored.append({
                "filename": Path(original_name).name,
                "sha256": actual_hash,
                "stored_name": stored_name,
                "uploaded_at": item.get("uploaded_at"),
                "chunks": len(chunks),
            })

        self.documents = restored
        self._rebuild_retriever()
        # Remove manifest entries for missing/corrupt/unreadable files.
        if self.storage_dir is not None:
            self._write_manifest()

    def _rebuild_retriever(self):
        self.retriever = BM25Retriever(self.chunks) if self.chunks else None

    def add_pdf(self, file_bytes: bytes, filename: str):
        """Validate, index and (when enabled) persist a PDF."""
        # Validate input before hashing so invalid types produce the documented
        # DocumentProcessingError rather than an unrelated TypeError.
        if not isinstance(filename, str) or not filename.lower().endswith(".pdf"):
            raise DocumentProcessingError("Only PDF documents are supported.")
        if not isinstance(file_bytes, bytes) or not file_bytes:
            raise DocumentProcessingError("The uploaded document is empty.")
        file_hash = hashlib.sha256(file_bytes).hexdigest()
        if any(item["sha256"] == file_hash for item in self.documents):
            return {
                "success": True,
                "duplicate": True,
                "filename": Path(filename).name,
                "chunks_added": 0,
                "total_chunks": len(self.chunks),
            }

        new_chunks = self.processor.process(file_bytes, filename)
        stored_name = None

        if self.storage_dir is not None:
            stored_name = f"{file_hash}.pdf"
            destination = self.storage_dir / stored_name
            if not destination.exists():
                temporary = destination.with_suffix(".pdf.tmp")
                temporary.write_bytes(file_bytes)
                os.replace(temporary, destination)

        self.chunks.extend(new_chunks)
        self._rebuild_retriever()

        record = {
            "filename": Path(filename).name,
            "sha256": file_hash,
            "stored_name": stored_name,
            "uploaded_at": __import__("datetime").datetime.now(
                __import__("datetime").timezone.utc
            ).isoformat(),
            "chunks": len(new_chunks),
        }
        self.documents.append(record)
        try:
            self._write_manifest()
        except OSError:
            # Roll back the in-memory addition if metadata cannot be saved.
            self.documents.pop()
            self.chunks = self.chunks[:-len(new_chunks)]
            self._rebuild_retriever()
            if stored_name and self.storage_dir:
                (self.storage_dir / stored_name).unlink(missing_ok=True)
            raise

        return {
            "success": True,
            "duplicate": False,
            "filename": Path(filename).name,
            "chunks_added": len(new_chunks),
            "total_chunks": len(self.chunks),
        }

    def delete_document(self, file_hash: str):
        """Delete one saved PDF and remove its chunks from the search index."""
        target = next(
            (item for item in self.documents if item["sha256"] == file_hash),
            None,
        )
        if target is None:
            return False

        self.documents.remove(target)
        if self.storage_dir is not None and target.get("stored_name"):
            path = self.storage_dir / target["stored_name"]
            path.unlink(missing_ok=True)

        remaining_hashes = {item["sha256"] for item in self.documents}
        rebuilt_chunks = []
        # Chunks are grouped by source name, so use stored document names.
        remaining_names = {item["filename"] for item in self.documents}
        rebuilt_chunks = [chunk for chunk in self.chunks
                          if chunk.source in remaining_names]
        self.chunks = rebuilt_chunks
        self._rebuild_retriever()
        self._write_manifest()
        return True

    def clear(self):
        """Remove all indexed documents and persisted PDF files."""
        if self.storage_dir is not None:
            for item in self.documents:
                stored_name = item.get("stored_name")
                if stored_name:
                    (self.storage_dir / stored_name).unlink(missing_ok=True)
        self.documents = []
        self.chunks = []
        self.retriever = None
        self._write_manifest()

    def search(self, query: str, top_k: int = 5):
        """Search all indexed documents."""
        if self.retriever is None:
            return []
        return self.retriever.search(query, top_k)
