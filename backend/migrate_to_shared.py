#!/usr/bin/env python3
"""
Migrate existing thread-scoped PDF collections to shared_documents collection.
"""
import asyncio
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


async def migrate_to_shared_collection():
    """Migrate all documents from thread-scoped collections to shared_documents."""
    
    from app.ai.rag.chroma_client import get_chroma_client
    
    chroma_client = get_chroma_client()
    
    logger.info("=" * 80)
    logger.info("MIGRATING THREAD-SCOPED COLLECTIONS TO SHARED_DOCUMENTS")
    logger.info("=" * 80)
    
    # Get all collections
    client = chroma_client.client
    all_collections = client.list_collections()
    
    thread_scoped_collections = [
        col.name for col in all_collections 
        if col.name.startswith("pdf_") and col.name != "shared_documents"
    ]
    
    logger.info(f"\nFound {len(thread_scoped_collections)} thread-scoped collections:")
    for col_name in thread_scoped_collections:
        count = chroma_client.get_collection_count(col_name)
        logger.info(f"  - {col_name}: {count} documents")
    
    if not thread_scoped_collections:
        logger.info("✓ No thread-scoped collections to migrate")
        return True
    
    total_migrated = 0
    
    # Migrate each collection
    for col_name in thread_scoped_collections:
        try:
            logger.info(f"\nMigrating {col_name}...")
            
            # Get all documents from thread-scoped collection
            collection = client.get_collection(col_name)
            all_docs = collection.get(
                include=["documents", "metadatas", "embeddings", ]
            )
            
            if not all_docs.get("ids", []):
                logger.info(f"  - No documents to migrate")
                continue
            
            doc_count = len(all_docs["ids"])
            logger.info(f"  - Found {doc_count} documents, starting migration...")
            
            # Add all documents to shared collection
            shared_collection = chroma_client.get_or_create_collection("shared_documents")
            
            # Process in batches to avoid overload
            batch_size = 50
            for start_idx in range(0, len(all_docs["ids"]), batch_size):
                end_idx = min(start_idx + batch_size, len(all_docs["ids"]))
                
                ids_batch = all_docs["ids"][start_idx:end_idx]
                docs_batch = all_docs.get("documents", [])[start_idx:end_idx]
                metadatas_batch = all_docs.get("metadatas", [])[start_idx:end_idx]
                embeddings_batch = all_docs.get("embeddings", [])[start_idx:end_idx]
                
                try:
                    shared_collection.add(
                        ids=ids_batch,
                        documents=docs_batch,
                        metadatas=metadatas_batch,
                        embeddings=embeddings_batch,
                    )
                    logger.info(f"    - Migrated batch {start_idx}-{end_idx}")
                except Exception as e:
                    logger.error(f"    ✗ Batch migration failed: {e}")
                    continue
            
            # Verify migration
            verify_count = chroma_client.get_collection_count("shared_documents")
            logger.info(f"  ✓ Migration complete. Shared collection now has {verify_count} total documents")
            total_migrated += doc_count
            
            # Delete the old collection
            try:
                client.delete_collection(col_name)
                logger.info(f"  ✓ Deleted old collection: {col_name}")
            except Exception as e:
                logger.warning(f"  ⚠ Could not delete {col_name}: {e}")
                
        except Exception as e:
            logger.error(f"✗ Error migrating {col_name}: {e}")
            import traceback
            traceback.print_exc()
            continue
    
    logger.info("\n" + "=" * 80)
    logger.info(f"✓ MIGRATION COMPLETE - {total_migrated} documents migrated")
    logger.info("=" * 80)
    
    # Final verification
    final_count = chroma_client.get_collection_count("shared_documents")
    logger.info(f"\nFinal shared_documents count: {final_count}")
    
    remaining_collections = [
        col.name for col in client.list_collections() 
        if col.name.startswith("pdf_")
    ]
    logger.info(f"Remaining pdf_* collections: {len(remaining_collections)}")
    if remaining_collections:
        for col_name in remaining_collections:
            logger.info(f"  - {col_name}")
    
    return True


if __name__ == "__main__":
    asyncio.run(migrate_to_shared_collection())
