"""
pgvector database setup and initialization
"""
import logging
from typing import Tuple, Optional
from backend.core.config import config
from backend.database.connection import get_connection_pool

logger = logging.getLogger(__name__)

# Global state
PGVECTOR_AVAILABLE = False
PGVECTOR_INIT_ERROR = None

# PostgreSQL availability check
try:
    import psycopg2
    PSYCOPG2_AVAILABLE = True
except ImportError:
    PSYCOPG2_AVAILABLE = False
    psycopg2 = None


def initialize_pgvector() -> Tuple[bool, Optional[str]]:
    """Initialize pgvector extension and create necessary tables/indexes"""
    global PGVECTOR_AVAILABLE, PGVECTOR_INIT_ERROR
    
    if not PSYCOPG2_AVAILABLE:
        PGVECTOR_INIT_ERROR = "psycopg2-binary not installed"
        return False, PGVECTOR_INIT_ERROR
    
    if not config.DATABASE_URL:
        PGVECTOR_INIT_ERROR = "DATABASE_URL not configured"
        return False, PGVECTOR_INIT_ERROR
    
    connection_pool = get_connection_pool()
    if not connection_pool:
        return False, "Database connection not available"
    
    try:
        conn = connection_pool.getconn()
        cursor = conn.cursor()
        
        # Check/create pgvector extension
        cursor.execute("SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'vector');")
        if not cursor.fetchone()[0]:
            try:
                cursor.execute("CREATE EXTENSION IF NOT EXISTS vector;")
                conn.commit()
                print("✅ Created pgvector extension")
            except Exception as e:
                conn.rollback()
                error_msg = f"Failed to create pgvector extension: {e}"
                PGVECTOR_INIT_ERROR = error_msg
                cursor.close()
                connection_pool.putconn(conn)
                return False, error_msg
        
        # Create table with 3072-dim vector (text-embedding-3-large)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS inquiries (
                id UUID PRIMARY KEY,
                description TEXT NOT NULL,
                embedding vector(3072),
                trade_name TEXT,
                country TEXT,
                reporter_type TEXT,
                case_created_on TIMESTAMP,
                dataset_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        # Create indexes
        cursor.execute("SELECT COUNT(*) FROM inquiries WHERE embedding IS NOT NULL;")
        data_count = cursor.fetchone()[0]
        
        if data_count > 0:
            try:
                cursor.execute("DROP INDEX IF EXISTS inquiries_embedding_idx;")
                cursor.execute("DROP INDEX IF EXISTS inquiries_embedding_hnsw_idx;")
                cursor.execute("""
                    CREATE INDEX inquiries_embedding_hnsw_idx 
                    ON inquiries USING hnsw (embedding vector_cosine_ops)
                    WITH (m = 16, ef_construction = 64);
                """)
                print(f"✅ Created HNSW index for {data_count} embeddings")
            except Exception as e:
                try:
                    cursor.execute("DROP INDEX IF EXISTS inquiries_embedding_idx;")
                    cursor.execute("""
                        CREATE INDEX inquiries_embedding_idx 
                        ON inquiries USING ivfflat (embedding vector_cosine_ops)
                        WITH (lists = 100);
                    """)
                    print(f"⚠️  Created IVFFlat index: {e}")
                except Exception:
                    pass
        
        # FTS index
        try:
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS inquiries_description_fts_idx 
                ON inquiries USING gin(to_tsvector('english', description));
            """)
            print("✅ Created Full-Text Search index")
        except Exception:
            pass
        
        # Metadata indexes
        for col in ['trade_name', 'country', 'reporter_type', 'case_created_on']:
            cursor.execute(f"CREATE INDEX IF NOT EXISTS idx_{col} ON inquiries({col});")
        
        # Initialize insights table
        try:
            from backend.database.insight_store import initialize_insights_table
            initialize_insights_table()
        except Exception:
            pass
        
        conn.commit()
        cursor.close()
        connection_pool.putconn(conn)
        PGVECTOR_AVAILABLE = True
        PGVECTOR_INIT_ERROR = None
        print("✅ pgvector initialized successfully")
        return True, None
        
    except Exception as e:
        error_msg = f"pgvector initialization failed: {e}"
        PGVECTOR_INIT_ERROR = error_msg
        return False, error_msg


def reinitialize_pgvector():
    """Reinitialize pgvector connection"""
    global PGVECTOR_AVAILABLE
    PGVECTOR_AVAILABLE = False
    return initialize_pgvector()


def get_pgvector_status():
    """Get pgvector initialization status"""
    from backend.rag.embedding import AZURE_EMBEDDING_CLIENT, model_dimension
    
    return {
        "available": PGVECTOR_AVAILABLE,
        "psycopg2_available": PSYCOPG2_AVAILABLE,
        "azure_embeddings_configured": config.use_azure_embeddings,
        "database_url_configured": bool(config.DATABASE_URL),
        "error": PGVECTOR_INIT_ERROR,
        "embedding_client_initialized": AZURE_EMBEDDING_CLIENT is not None,
        "embedding_dimension": model_dimension
    }


# Initialize pgvector on module load
if PSYCOPG2_AVAILABLE and config.DATABASE_URL:
    initialize_pgvector()

