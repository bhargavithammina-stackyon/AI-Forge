#!/usr/bin/env python3
"""
End-to-end test for cross-thread RAG access.
Tests that documents uploaded in one thread can be queried from another thread.
"""
import asyncio
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


async def test_cross_thread_rag():
    """Test cross-thread RAG access."""
    
    from app.services.rag_service import get_rag_service
    from app.ai.rag.chroma_client import get_chroma_client
    
    rag_service = get_rag_service()
    chroma_client = get_chroma_client()
    
    logger.info("=" * 80)
    logger.info("CROSS-THREAD RAG ACCESS TEST")
    logger.info("=" * 80)
    
    # Test parameters
    thread_a_id = "thread_a_12345"
    thread_b_id = "thread_b_67890"
    different_user_thread = "user_b_thread_xyz"
    
    # Test data
    test_file_id = "test_pdf_001"
    test_file_name = "strategy_document.pdf"
    test_chunks = [
        "Our company strategy focuses on innovation and customer satisfaction",
        "We plan to expand to three new markets this year",
        "Revenue growth target is 25% year-over-year",
    ]
    
    logger.info("\n[SETUP] Adding test documents to shared collection...")
    
    # Simulate indexing a PDF in Thread A
    try:
        test_metadata = []
        doc_ids = []
        for i, chunk in enumerate(test_chunks):
            doc_ids.append(f"{test_file_id}_chunk_{i}")
            test_metadata.append({
                "file_id": test_file_id,
                "file_name": test_file_name,
                "page_number": i + 1,
                "chunk_index": i,
                "thread_id": thread_a_id,  # Uploaded in Thread A
            })
        
        await chroma_client.add_documents(
            collection_name="shared_documents",
            documents=test_chunks,
            ids=doc_ids,
            metadatas=test_metadata,
            batch_size=1,
        )
        logger.info(f"✓ Added {len(test_chunks)} test documents (from Thread A)")
        
    except Exception as e:
        logger.error(f"✗ Failed to add test documents: {e}")
        return False
    
    # Test 1: Query from Thread A (same thread that uploaded)
    logger.info(f"\n[TEST 1] Query from Thread A (uploader)...")
    try:
        chunks = await rag_service.retrieve_relevant_chunks(
            thread_id=thread_a_id,
            query="What is the revenue target?",
            n_results=2,
        )
        
        if chunks:
            logger.info(f"✓ Retrieved {len(chunks)} chunks from Thread A")
            for i, chunk in enumerate(chunks):
                meta = chunk.get("metadata", {})
                logger.info(f"  Chunk {i+1}: {chunk.get('text', '')[:60]}...")
                logger.info(f"    From: {meta.get('file_name')} (uploaded in {meta.get('thread_id')})")
        else:
            logger.warning("⚠ NO CHUNKS RETRIEVED from Thread A")
            
    except Exception as e:
        logger.error(f"✗ Query from Thread A failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Test 2: Query from Thread B (different thread)
    logger.info(f"\n[TEST 2] Query from Thread B (different thread)...")
    try:
        chunks = await rag_service.retrieve_relevant_chunks(
            thread_id=thread_b_id,
            query="What is the company's revenue growth target?",
            n_results=2,
        )
        
        if chunks:
            logger.info(f"✓ CROSS-THREAD SUCCESS: Retrieved {len(chunks)} chunks from Thread B")
            logger.info("  (Thread B can access Thread A's documents!)")
            for i, chunk in enumerate(chunks):
                meta = chunk.get("metadata", {})
                logger.info(f"  Chunk {i+1}: {chunk.get('text', '')[:60]}...")
                logger.info(f"    From: {meta.get('file_name')} (originally from {meta.get('thread_id')})")
        else:
            logger.warning("✗ CROSS-THREAD FAILED: NO CHUNKS RETRIEVED from Thread B")
            logger.warning("  (Thread B cannot access Thread A's documents)")
            return False
            
    except Exception as e:
        logger.error(f"✗ Query from Thread B failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Test 3: Query from different user's thread
    logger.info(f"\n[TEST 3] Query from different user's thread...")
    try:
        chunks = await rag_service.retrieve_relevant_chunks(
            thread_id=different_user_thread,
            query="market expansion",
            n_results=1,
        )
        
        if chunks:
            logger.info(f"✓ MULTI-USER SUCCESS: Retrieved {len(chunks)} chunks from User B's thread")
            logger.info("  (Any authenticated user can access all shared documents!)")
            for chunk in chunks:
                meta = chunk.get("metadata", {})
                logger.info(f"  From: {meta.get('file_name')} (originally from {meta.get('thread_id')})")
        else:
            logger.warning("✗ MULTI-USER FAILED: NO CHUNKS RETRIEVED from User B's thread")
            return False
            
    except Exception as e:
        logger.error(f"✗ Query from User B's thread failed: {e}")
        return False
    
    # Test 4: Verify citation metadata is preserved
    logger.info(f"\n[TEST 4] Citation metadata verification...")
    try:
        chunks = await rag_service.retrieve_relevant_chunks(
            thread_id=different_user_thread,
            query="strategy",
            n_results=1,
        )
        
        if chunks:
            chunk = chunks[0]
            meta = chunk.get("metadata", {})
            
            required_fields = ["file_id", "file_name", "page_number", "thread_id"]
            missing = [f for f in required_fields if f not in meta]
            
            if not missing:
                logger.info(f"✓ All citation metadata present:")
                for field in required_fields:
                    logger.info(f"  {field}: {meta.get(field)}")
            else:
                logger.warning(f"⚠ Missing metadata fields: {missing}")
        else:
            logger.warning("⚠ Could not retrieve chunks for metadata test")
            
    except Exception as e:
        logger.error(f"✗ Metadata verification failed: {e}")
        return False
    
    # Cleanup
    logger.info(f"\n[CLEANUP] Removing test documents...")
    try:
        chroma_client.delete_documents(
            collection_name="shared_documents",
            ids=doc_ids
        )
        logger.info("✓ Test documents removed")
    except Exception as e:
        logger.warning(f"⚠ Could not clean up test documents: {e}")
    
    logger.info("\n" + "=" * 80)
    logger.info("✓ ALL CROSS-THREAD TESTS PASSED")
    logger.info("=" * 80)
    return True


if __name__ == "__main__":
    success = asyncio.run(test_cross_thread_rag())
    exit(0 if success else 1)
