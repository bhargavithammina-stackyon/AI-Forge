"""ChromaDB client for vector storage and retrieval."""
import logging
import os
from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain_core.embeddings import Embeddings
from langchain_openai import OpenAIEmbeddings

from app.core.config import settings


logger = logging.getLogger(__name__)


class ChromaDBClient:
    """Wrapper around ChromaDB for document storage and retrieval."""

    def __init__(self, embeddings_model: str | None = None):
        """Initialize ChromaDB client with persistent storage and embeddings."""
        # Ensure persistent directory exists
        persist_dir = settings.chroma_persist_dir or "./chroma_db"
        os.makedirs(persist_dir, exist_ok=True)

        # Initialize ChromaDB with persistent settings
        self.chroma_settings = ChromaSettings(
            is_persistent=True,
            persist_directory=persist_dir,
            allow_reset=False,
        )
        self.client = chromadb.Client(self.chroma_settings)

        self.embeddings_model = embeddings_model or settings.litellm_embedding_model
        self.embeddings = self._build_embeddings_client(self.embeddings_model)

    def _build_embeddings_client(self, embeddings_model: str) -> Embeddings:
        """Use LiteLLM's OpenAI-compatible embeddings endpoint."""
        base_url = settings.litellm_proxy_url.rstrip("/")
        if not base_url.endswith("/v1"):
            base_url = f"{base_url}/v1"
        return OpenAIEmbeddings(
            model=embeddings_model,
            api_key=settings.litellm_virtual_key,
            base_url=base_url,
        )

    def get_or_create_collection(
        self, collection_name: str, metadata: dict[str, Any] | None = None
    ) -> Any:
        """Get or create a collection in ChromaDB."""
        if metadata:
            return self.client.get_or_create_collection(
                name=collection_name,
                metadata=metadata,
            )
        return self.client.get_or_create_collection(name=collection_name)

    async def add_documents(
        self,
        collection_name: str,
        documents: list[str],
        metadatas: list[dict[str, Any]] | None = None,
        ids: list[str] | None = None,
        batch_size: int | None = None,
    ) -> None:
        """Add documents to a collection with batched embeddings."""
        if not documents:
            return

        collection = self.get_or_create_collection(collection_name)
        safe_batch_size = max(1, batch_size or settings.embedding_batch_size)
        all_ids = ids or [str(i) for i in range(len(documents))]
        all_metadatas = metadatas or [{} for _ in documents]

        for start in range(0, len(documents), safe_batch_size):
            end = start + safe_batch_size
            doc_batch = documents[start:end]
            id_batch = all_ids[start:end]
            metadata_batch = all_metadatas[start:end]

            logger.info(
                "Embedding batch for collection=%s start=%s end=%s size=%s",
                collection_name,
                start,
                min(end, len(documents)),
                len(doc_batch),
            )

            embeddings_list = await self.embeddings.aembed_documents(doc_batch)

            # Chroma rejects fully empty metadata dicts in some setups.
            if any(bool(m) for m in metadata_batch):
                collection.add(
                    ids=id_batch,
                    embeddings=embeddings_list,
                    documents=doc_batch,
                    metadatas=metadata_batch,
                )
            else:
                collection.add(
                    ids=id_batch,
                    embeddings=embeddings_list,
                    documents=doc_batch,
                )

    async def query_documents(
        self,
        collection_name: str,
        query_text: str,
        n_results: int = 5,
        where_filter: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Retrieve similar documents from a collection."""
        collection = self.get_or_create_collection(collection_name)
        logger.info(
            "Querying collection=%s n_results=%s filter=%s query=%s",
            collection_name,
            n_results,
            where_filter,
            query_text[:120],
        )

        # Generate query embedding
        query_embedding = await self.embeddings.aembed_query(query_text)

        # Query collection
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        return results

    def delete_documents(
        self,
        collection_name: str,
        where_filter: dict[str, Any] | None = None,
        ids: list[str] | None = None,
    ) -> None:
        """Delete documents in a collection by ids or metadata filter."""
        collection = self.get_or_create_collection(collection_name)
        if ids:
            collection.delete(ids=ids)
            return
        if where_filter:
            collection.delete(where=where_filter)

    def get_documents(
        self,
        collection_name: str,
        where_filter: dict[str, Any] | None = None,
        limit: int = 10,
    ) -> dict[str, Any]:
        """Read documents and metadata from a collection."""
        collection = self.get_or_create_collection(collection_name)
        return collection.get(
            where=where_filter,
            limit=limit,
            include=["documents", "metadatas"],
        )

    def get_collection_count(self, collection_name: str) -> int:
        """Get number of documents in a collection."""
        try:
            collection = self.client.get_collection(collection_name)
            return collection.count()
        except Exception:
            return 0

    def delete_collection(self, collection_name: str) -> None:
        """Delete a collection."""
        try:
            self.client.delete_collection(collection_name)
        except Exception:
            pass


# Global instance
_chroma_client = None


def get_chroma_client() -> ChromaDBClient:
    """Get or create global ChromaDB client."""
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = ChromaDBClient()
    return _chroma_client
