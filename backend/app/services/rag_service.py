"""Service for RAG operations: PDF indexing, retrieval, and context augmentation."""
import logging
import re
from typing import Any

from langchain_text_splitters import RecursiveCharacterTextSplitter
from PyPDF2 import PdfReader

from app.ai.rag.chroma_client import get_chroma_client
from app.core.config import settings


logger = logging.getLogger(__name__)


class RAGService:
    """Service for handling RAG operations with PDFs."""

    def __init__(self):
        self.chroma_client = get_chroma_client()
        # Chunk size: 1000 chars, overlap: 200 chars for context continuity
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            separators=["\n\n", "\n", " ", ""],
        )

    def preprocess_text(self, text: str) -> str:
        """Clean extracted PDF text before chunking.

        Removes control noise, fixes common PDF line-wrap artifacts, and normalizes spacing
        while preserving paragraph boundaries needed for chunking.
        """
        cleaned = text.replace("\x00", " ").replace("\r", "\n")
        cleaned = re.sub(r"(\w)-\n(\w)", r"\1\2", cleaned)
        cleaned = re.sub(r"(?<!\n)\n(?!\n)", " ", cleaned)
        cleaned = re.sub(r"[ \t]+", " ", cleaned)
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
        return cleaned.strip()

    async def _ocr_pdf_page(self, file_path: str, page_index: int) -> str:
        """OCR a single PDF page when extract_text returns empty."""
        try:
            import pypdfium2 as pdfium
            import pytesseract
        except Exception:
            return ""

        try:
            pdf = pdfium.PdfDocument(file_path)
            page = pdf[page_index]
            pil_image = page.render(scale=2).to_pil()
            return pytesseract.image_to_string(pil_image, lang=settings.ocr_language).strip()
        except Exception:
            logger.exception("OCR failed for file=%s page_index=%s", file_path, page_index)
            return ""

    async def extract_pdf_pages(self, file_path: str) -> list[dict[str, Any]]:
        """Extract text from PDF page by page, with optional OCR fallback."""
        try:
            pdf_reader = PdfReader(file_path)
            pages: list[dict[str, Any]] = []
            for page_num, page in enumerate(pdf_reader.pages):
                page_text = page.extract_text()
                source = "text"

                if (not page_text or not page_text.strip()) and settings.enable_pdf_ocr and page_num < settings.ocr_max_pages:
                    page_text = await self._ocr_pdf_page(file_path, page_num)
                    source = "ocr" if page_text else "text"

                if page_text and page_text.strip():
                    processed_text = self.preprocess_text(page_text)
                    if not processed_text:
                        continue
                    pages.append(
                        {
                            "page_number": page_num + 1,
                            "text": processed_text,
                            "source": source,
                        }
                    )
            logger.info("Extracted %s non-empty pages from PDF %s", len(pages), file_path)
            return pages
        except Exception as e:
            logger.exception("Failed to extract PDF text from %s", file_path)
            raise ValueError(f"Failed to extract PDF text: {str(e)}") from e

    async def index_pdf(
        self,
        file_id: str,
        file_name: str,
        file_path: str,
        thread_id: str,
    ) -> dict[str, Any]:
        """Index or re-index a PDF file into ChromaDB with chunking."""
        logger.info("Indexing PDF file_id=%s file_name=%s thread_id=%s", file_id, file_name, thread_id)
        pages = await self.extract_pdf_pages(file_path)

        if not pages:
            raise ValueError("PDF contains no extractable text")

        # Use shared global collection for all PDFs
        collection_name = "shared_documents"

        # Reindex safely: remove previous vectors for this file, then add fresh chunks.
        self.chroma_client.delete_documents(collection_name=collection_name, where_filter={"file_id": file_id})

        chunks: list[str] = []
        doc_ids: list[str] = []
        metadatas: list[dict[str, Any]] = []

        global_chunk_index = 0
        for page in pages:
            page_number = int(page["page_number"])
            page_text = str(page["text"])
            source = str(page["source"])
            page_chunks = self.text_splitter.split_text(page_text)

            for page_chunk_index, chunk in enumerate(page_chunks):
                chunks.append(chunk)
                doc_ids.append(f"{file_id}_p{page_number}_c{page_chunk_index}")
                metadatas.append(
                    {
                        "file_id": file_id,
                        "file_name": file_name,
                        "chunk_index": global_chunk_index,
                        "page_chunk_index": page_chunk_index,
                        "page_number": page_number,
                        "thread_id": thread_id,
                        "source": source,
                    }
                )
                global_chunk_index += 1

        if not chunks:
            raise ValueError("PDF text could not be split into chunks")

        await self.chroma_client.add_documents(
            collection_name=collection_name,
            documents=chunks,
            ids=doc_ids,
            metadatas=metadatas,
            batch_size=settings.embedding_batch_size,
        )

        logger.info(
            "Indexed PDF file_id=%s thread_id=%s chunks=%s to shared collection",
            file_id,
            thread_id,
            len(chunks),
        )

        return {
            "file_id": file_id,
            "file_name": file_name,
            "chunks_count": len(chunks),
            "collection_name": collection_name,
            "indexed": True,
            "ocr_enabled": settings.enable_pdf_ocr,
        }

    async def retrieve_relevant_chunks(
        self,
        thread_id: str,
        query: str,
        n_results: int = 5,
        where_filter: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Retrieve relevant document chunks from global shared PDFs."""
        collection_name = "shared_documents"

        if self.chroma_client.get_collection_count(collection_name) == 0:
            logger.info("No indexed documents found in shared collection")
            return []

        logger.info(
            "Retrieving chunks for thread_id=%s query=%s n_results=%s filter=%s",
            thread_id,
            query[:120],
            n_results,
            where_filter,
        )

        results = await self.chroma_client.query_documents(
            collection_name=collection_name,
            query_text=query,
            n_results=n_results,
            where_filter=where_filter,
        )

        documents = results.get("documents", [[]])[0] if results.get("documents") else []
        metadatas = results.get("metadatas", [[]])[0] if results.get("metadatas") else []
        distances = results.get("distances", [[]])[0] if results.get("distances") else []
        ids = results.get("ids", [[]])[0] if results.get("ids") else []

        normalized: list[dict[str, Any]] = []
        for index, text in enumerate(documents):
            metadata = metadatas[index] if index < len(metadatas) else {}
            distance = distances[index] if index < len(distances) else None
            doc_id = ids[index] if index < len(ids) else f"chunk_{index}"
            score = (1.0 / (1.0 + float(distance))) if distance is not None else None
            normalized.append(
                {
                    "source_id": str(doc_id),
                    "text": text,
                    "metadata": metadata,
                    "distance": distance,
                    "score": score,
                }
            )
        logger.info("Retrieved %s chunks for thread_id=%s", len(normalized), thread_id)
        return normalized

    async def get_rag_context(
        self,
        thread_id: str,
        query: str,
        n_chunks: int = 5,
        where_filter: dict[str, Any] | None = None,
    ) -> str:
        """Get augmented context for a query from indexed PDFs."""
        chunks = await self.retrieve_relevant_chunks(
            thread_id=thread_id,
            query=query,
            n_results=n_chunks,
            where_filter=where_filter,
        )

        if not chunks:
            return ""

        context = "\n\n---\n\n".join(str(chunk.get("text", "")) for chunk in chunks)
        return context

    def delete_thread_documents(self, thread_id: str) -> None:
        """Delete all documents uploaded in a specific thread from shared collection (cleanup)."""
        collection_name = "shared_documents"
        # Filter by thread_id metadata to delete only this thread's uploads
        self.chroma_client.delete_documents(
            collection_name=collection_name,
            where_filter={"thread_id": thread_id}
        )

    def delete_file_documents(self, thread_id: str, file_id: str) -> None:
        """Delete all indexed chunks for one file from shared collection."""
        collection_name = "shared_documents"
        self.chroma_client.delete_documents(collection_name=collection_name, where_filter={"file_id": file_id})

    def get_file_documents(self, thread_id: str, file_id: str, limit: int = 20) -> dict[str, Any]:
        """Inspect indexed chunks for one file in shared collection (debug/admin API use)."""
        collection_name = "shared_documents"
        return self.chroma_client.get_documents(
            collection_name=collection_name,
            where_filter={"file_id": file_id},
            limit=limit,
        )

    def get_thread_documents(
        self,
        thread_id: str,
        where_filter: dict[str, Any] | None = None,
        limit: int = 200,
    ) -> list[dict[str, Any]]:
        """Return ordered indexed chunks from shared collection, useful for extraction-style requests."""
        collection_name = "shared_documents"
        if self.chroma_client.get_collection_count(collection_name) == 0:
            return []

        # Merge thread_id filter with any additional filters
        combined_filter = where_filter or {}
        if "thread_id" not in combined_filter:
            combined_filter = {**combined_filter, "thread_id": thread_id}

        raw = self.chroma_client.get_documents(
            collection_name=collection_name,
            where_filter=combined_filter,
            limit=limit,
        )
        ids = raw.get("ids") or []
        documents = raw.get("documents") or []
        metadatas = raw.get("metadatas") or []

        normalized: list[dict[str, Any]] = []
        for index, text in enumerate(documents):
            metadata = metadatas[index] if index < len(metadatas) else {}
            doc_id = ids[index] if index < len(ids) else f"chunk_{index}"
            normalized.append(
                {
                    "source_id": str(doc_id),
                    "text": text,
                    "metadata": metadata,
                }
            )

        normalized.sort(
            key=lambda item: (
                str((item.get("metadata") or {}).get("file_name", "")),
                int((item.get("metadata") or {}).get("page_number", 0) or 0),
                int((item.get("metadata") or {}).get("page_chunk_index", 0) or 0),
                int((item.get("metadata") or {}).get("chunk_index", 0) or 0),
            )
        )
        return normalized


# Global instance
_rag_service = None


def get_rag_service() -> RAGService:
    """Get or create global RAG service."""
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service
