"""
AgentX Document Intelligence

Responsibilities:
1. Validate uploaded PDF documents.
2. Extract text from PDF pages.
3. Divide extracted text into smaller chunks.
4. Retrieve relevant chunks using BM25 ranking.
"""

import re
import math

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

        if not filename.lower().endswith(".pdf"):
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
            reader = PdfReader(BytesIO(file_bytes), strict=False)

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

                page_chunks = self._chunk_text(text)

                for chunk_index, chunk_text in enumerate(page_chunks):

                    chunks.append(
                        DocumentChunk(
                            text=chunk_text,
                            source=source,
                            page_number=page_index + 1,
                            chunk_index=chunk_index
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
    Rank document chunks using BM25 relevance scoring.

    BM25 is a traditional information-retrieval ranking method.
    It does not require an external AI model.
    """

    def __init__(self, chunks):

        self.chunks = chunks

        self.documents = [
            self._tokenize(chunk.text)
            for chunk in chunks
        ]

        self.document_count = len(self.documents)

        self.average_length = (
            sum(len(doc) for doc in self.documents)
            / self.document_count
            if self.document_count else 0
        )

        self.document_frequency = Counter()

        for document in self.documents:
            self.document_frequency.update(set(document))

        self.k1 = 1.5
        self.b = 0.75

    @staticmethod
    def _tokenize(text: str):

        return re.findall(
            r"\b\w+\b",
            text.lower()
        )

    def search(self, query: str, top_k: int = 5):
        """Return the most relevant document chunks."""

        if not isinstance(query, str) or not query.strip():
            return []

        if not isinstance(top_k, int) or isinstance(top_k, bool):
            return []

        if top_k <= 0 or not self.documents:
            return []

        query_terms = set(self._tokenize(query))

        if not query_terms:
            return []

        scores = []

        for index, document in enumerate(self.documents):

            frequencies = Counter(document)
            document_length = len(document)

            score = 0.0

            for term in query_terms:

                term_frequency = frequencies[term]

                if not term_frequency:
                    continue

                doc_frequency = self.document_frequency[term]

                idf = math.log(
                    1 + (
                        self.document_count - doc_frequency + 0.5
                    ) / (doc_frequency + 0.5)
                )

                denominator = term_frequency + self.k1 * (
                    1 - self.b
                    + self.b * document_length
                    / self.average_length
                )

                score += (
                    idf
                    * term_frequency
                    * (self.k1 + 1)
                    / denominator
                )

            if score > 0:

                scores.append((score, index))

        scores.sort(reverse=True)

        results = []

        for score, index in scores[:top_k]:

            chunk = self.chunks[index]

            results.append({
                "text": chunk.text,
                "source": chunk.source,
                "page": chunk.page_number,
                "score": round(score, 4)
            })

        return results


class DocumentSearchEngine:
    """High-level interface for processing and searching documents."""

    def __init__(self):

        self.processor = PDFDocumentProcessor()
        self.chunks = []
        self.retriever = None

    def add_pdf(self, file_bytes: bytes, filename: str):

        new_chunks = self.processor.process(
            file_bytes,
            filename
        )

        self.chunks.extend(new_chunks)

        self.retriever = BM25Retriever(self.chunks)

        return {
            "success": True,
            "filename": filename,
            "chunks_added": len(new_chunks),
            "total_chunks": len(self.chunks)
        }

    def search(self, query: str, top_k: int = 5):

        if self.retriever is None:
            return []

        return self.retriever.search(query, top_k)