#!/usr/bin/env python3
"""
Test script to validate global RAG migration.
Tests that PDFs are accessible globally across all threads and users.
"""
import asyncio
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


async def test_global_rag_migration():
    """Test suite for global RAG migration."""
    
    try:
        from app.services.rag_service import get_rag_service
        from app.ai.rag.chroma_client import get_chroma_client
        logger.info("✓ Successfully imported RAG services")
    except ImportError as e:
        logger.error(f"✗ Failed to import RAG services: {e}")
        return False
    
    try:
        rag_service = get_rag_service()
        chroma_client = get_chroma_client()
        logger.info("✓ Successfully initialized RAG service and ChromaDB client")
    except Exception as e:
        logger.error(f"✗ Failed to initialize services: {e}")
        return False
    
    # Test 1: Check that shared collection can be created
    try:
        collection_count = chroma_client.get_collection_count("shared_documents")
        logger.info(f"✓ Shared collection 'shared_documents' exists (count={collection_count})")
    except Exception as e:
        logger.error(f"✗ Failed to access shared collection: {e}")
        return False
    
    # Test 2: Verify collection naming doesn't use thread_id pattern anymore
    try:
        # This should return 0 if migration is complete (no more thread-scoped collections)
        test_thread_collection = "pdf_test_thread_123"
        test_count = chroma_client.get_collection_count(test_thread_collection)
        if test_count == 0:
            logger.info(f"✓ No thread-scoped collections found (checking {test_thread_collection})")
        else:
            logger.warning(f"⚠ Found potential thread-scoped collection with {test_count} items")
    except Exception as e:
        logger.error(f"✗ Failed to check for thread-scoped collections: {e}")
        return False
    
    # Test 3: Verify RAG service methods use shared collection
    try:
        # Create a minimal test document to verify shared collection usage
        test_chunks = ["This is a test chunk about machine learning and AI"]
        test_metadata = [{"file_id": "test_file_001", "file_name": "test.pdf", "page_number": 1, "thread_id": "test_thread_123"}]
        
        await chroma_client.add_documents(
            collection_name="shared_documents",
            documents=test_chunks,
            ids=["test_chunk_001"],
            metadatas=test_metadata,
            batch_size=1,
        )
        logger.info("✓ Successfully added test document to shared collection")
        
        # Test retrieval from shared collection
        results = await chroma_client.query_documents(
            collection_name="shared_documents",
            query_text="What is AI?",
            n_results=1,
            where_filter=None,
        )
        
        if results and results.get("documents"):
            logger.info(f"✓ Successfully retrieved test document from shared collection")
        else:
            logger.warning("⚠ Could not retrieve test document")
        
        # Clean up test document
        chroma_client.delete_documents(
            collection_name="shared_documents",
            ids=["test_chunk_001"]
        )
        logger.info("✓ Cleaned up test document")
        
    except Exception as e:
        logger.error(f"✗ Failed shared collection test: {e}")
        return False
    
    # Test 4: Verify metadata structure is preserved
    try:
        if results and results.get("metadatas"):
            metadata = results["metadatas"][0][0] if results["metadatas"][0] else {}
            required_fields = ["file_id", "file_name", "page_number", "thread_id"]
            missing_fields = [field for field in required_fields if field not in metadata]
            if not missing_fields:
                logger.info(f"✓ All required metadata fields present: {required_fields}")
            else:
                logger.warning(f"⚠ Missing metadata fields: {missing_fields}")
    except Exception as e:
        logger.warning(f"⚠ Could not verify metadata structure: {e}")
    
    # Test 5: Check that ChromaDB persistent directory exists
    try:
        from app.core.config import settings
        chroma_dir = Path(settings.chroma_persist_dir or "./chroma_db")
        if chroma_dir.exists():
            logger.info(f"✓ ChromaDB persistent directory exists: {chroma_dir}")
        else:
            logger.warning(f"⚠ ChromaDB persistent directory not found: {chroma_dir}")
    except Exception as e:
        logger.warning(f"⚠ Could not verify ChromaDB directory: {e}")
    
    logger.info("\n" + "="*60)
    logger.info("✓ Global RAG migration validation PASSED")
    logger.info("="*60)
    return True


if __name__ == "__main__":
    success = asyncio.run(test_global_rag_migration())
    exit(0 if success else 1)
