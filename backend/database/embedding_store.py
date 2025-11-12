"""
Embedding storage operations - Store embeddings in PostgreSQL
"""
import logging
import numpy as np
from typing import List, Dict
from backend.database.connection import get_connection_pool
from backend.rag.embedding import generate_embeddings
from backend.database.pgvector import PGVECTOR_AVAILABLE

logger = logging.getLogger(__name__)


async def store_embeddings(inquiries: List[Dict]):
    """Generate embeddings for inquiries and store in PostgreSQL"""
    if not PGVECTOR_AVAILABLE or not inquiries:
        return
    
    connection_pool = get_connection_pool()
    if not connection_pool:
        logger.warning("Database connection pool not available")
        return
    
    conn = None
    try:
        conn = connection_pool.getconn()
        cursor = conn.cursor()
        
        texts = [inq['description'] for inq in inquiries]
        
        # Generate embeddings using Azure OpenAI
        embeddings = await generate_embeddings(texts)
        
        if not isinstance(embeddings, np.ndarray):
            embeddings = np.array(embeddings)
        
        # Batch insert
        for i, inq in enumerate(inquiries):
            cursor.execute("""
                INSERT INTO inquiries (id, description, embedding, trade_name, country, reporter_type, case_created_on, dataset_id)
                VALUES (%s, %s, %s::vector, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    description = EXCLUDED.description,
                    embedding = EXCLUDED.embedding,
                    trade_name = EXCLUDED.trade_name,
                    country = EXCLUDED.country,
                    reporter_type = EXCLUDED.reporter_type,
                    case_created_on = EXCLUDED.case_created_on,
                    dataset_id = EXCLUDED.dataset_id
            """, (
                inq['id'], inq['description'], str(embeddings[i].tolist()),
                inq.get('trade_name', ''), inq.get('country', ''),
                inq.get('reporter_type', ''), inq.get('case_created_on'),
                inq.get('dataset_id', '')
            ))
        
        conn.commit()
        
        # Create/recreate index
        try:
            cursor.execute("SELECT COUNT(*) FROM inquiries WHERE embedding IS NOT NULL;")
            total = cursor.fetchone()[0]
            if total >= 10:
                cursor.execute("DROP INDEX IF EXISTS inquiries_embedding_idx;")
                cursor.execute("DROP INDEX IF EXISTS inquiries_embedding_hnsw_idx;")
                try:
                    cursor.execute("""
                        CREATE INDEX inquiries_embedding_hnsw_idx 
                        ON inquiries USING hnsw (embedding vector_cosine_ops)
                        WITH (m = 16, ef_construction = 64);
                    """)
                    conn.commit()
                except Exception:
                    cursor.execute("""
                        CREATE INDEX inquiries_embedding_idx 
                        ON inquiries USING ivfflat (embedding vector_cosine_ops)
                        WITH (lists = 100);
                    """)
                    conn.commit()
        except Exception:
            conn.rollback()
            conn.commit()
        
        cursor.close()
        print(f"✅ Stored {len(inquiries)} embeddings")
        
    except Exception as e:
        logger.error(f"Embedding storage failed: {e}")
        if conn:
            conn.rollback()
    finally:
        if conn:
            connection_pool.putconn(conn)

