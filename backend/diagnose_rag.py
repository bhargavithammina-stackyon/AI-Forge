#!/usr/bin/env python3
"""
Diagnostic script to troubleshoot cross-thread RAG access.
"""
import asyncio
import logging
from pathlib import Path

logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


async def diagnose_rag_issue():
    """Diagnose what's wrong with cross-thread RAG access."""
    
    from app.ai.rag.chroma_client import get_chroma_client
    
    chroma_client = get_chroma_client()
    
    logger.info("=" * 80)
    logger.info("RAG CROSS-THREAD ACCESS DIAGNOSTIC")
    logger.info("=" * 80)
    
    # Check 1: List all collections
    try:
        client = chroma_client.client
        all_collections = client.list_collections()
        logger.info(f"\n[1] All ChromaDB collections:")
        for col in all_collections:
            count = chroma_client.get_collection_count(col.name)
            logger.info(f"    - {col.name}: {count} documents")
        
        if not all_collections:
            logger.warning("    ⚠ NO COLLECTIONS FOUND - Are any PDFs indexed?")
    except Exception as e:
        logger.error(f"✗ Error listing collections: {e}")
        return False
    
    # Check 2: Examine shared_documents collection
    try:
        count = chroma_client.get_collection_count("shared_documents")
        logger.info(f"\n[2] Shared collection status:")
        logger.info(f"    Count: {count} documents")
        
        if count > 0:
            # Get sample documents
            raw = chroma_client.get_documents(
                collection_name="shared_documents",
                where_filter=None,
                limit=3,
            )
            
            logger.info(f"\n[3] Sample documents in shared collection:")
            if raw.get("documents"):
                for i, (doc, meta, id_) in enumerate(zip(
                    raw.get("documents", []),
                    raw.get("metadatas", []),
                    raw.get("ids", [])
                )):
                    logger.info(f"\n    Document {i+1}:")
                    logger.info(f"      ID: {id_}")
                    logger.info(f"      Text: {doc[:100]}...")
                    logger.info(f"      Metadata: {meta}")
        else:
            logger.warning("    ⚠ Shared collection is EMPTY - No PDFs indexed")
    except Exception as e:
        logger.error(f"✗ Error examining shared collection: {e}")
        return False
    
    # Check 3: Test retrieve_relevant_chunks without thread_id filter
    try:
        from app.services.rag_service import get_rag_service
        rag_service = get_rag_service()
        
        logger.info(f"\n[4] Testing retrieve_relevant_chunks():")
        
        # Try a simple query
        query = "test"
        test_thread_id = "test_thread_999"
        
        chunks = await rag_service.retrieve_relevant_chunks(
            thread_id=test_thread_id,
            query=query,
            n_results=3,
            where_filter=None,
        )
        
        logger.info(f"    Query: '{query}'")
        logger.info(f"    Thread: {test_thread_id}")
        logger.info(f"    Results: {len(chunks)} chunks")
        
        if chunks:
            for i, chunk in enumerate(chunks):
                logger.info(f"\n      Chunk {i+1}:")
                logger.info(f"        Source: {chunk.get('source_id')}")
                logger.info(f"        Score: {chunk.get('score')}")
                meta = chunk.get('metadata', {})
                logger.info(f"        File: {meta.get('file_name')}")
                logger.info(f"        Thread: {meta.get('thread_id')}")
                logger.info(f"        Text: {chunk.get('text', '')[:80]}...")
        else:
            logger.warning("    ⚠ NO CHUNKS RETRIEVED - Query might be returning 0 results")
            
    except Exception as e:
        logger.error(f"✗ Error testing retrieve_relevant_chunks: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Check 4: Check ChromaDB directory and files
    try:
        from app.core.config import settings
        chroma_dir = Path(settings.chroma_persist_dir or "./chroma_db")
        
        logger.info(f"\n[5] ChromaDB storage:")
        logger.info(f"    Path: {chroma_dir}")
        logger.info(f"    Exists: {chroma_dir.exists()}")
        
        if chroma_dir.exists():
            files = list(chroma_dir.glob("**/*"))
            logger.info(f"    Files: {len(files)} items")
            for f in files[:5]:
                logger.info(f"      - {f.name} ({f.stat().st_size} bytes)")
    except Exception as e:
        logger.error(f"✗ Error checking ChromaDB directory: {e}")
    
    logger.info("\n" + "=" * 80)
    logger.info("DIAGNOSTIC COMPLETE")
    logger.info("=" * 80)


if __name__ == "__main__":
    asyncio.run(diagnose_rag_issue())
