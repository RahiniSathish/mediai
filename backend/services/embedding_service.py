"""
Embedding service - generates and stores embeddings using pgvector (PostgreSQL)
"""
import psycopg2
from psycopg2.pool import ThreadedConnectionPool
from backend.config import config
import numpy as np

# Try to import sentence-transformers
try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    SentenceTransformer = None
except Exception as e:
    print(f"Warning: sentence-transformers import failed: {e}")
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    SentenceTransformer = None

# Try to import psycopg2
try:
    import psycopg2
    PSYCOPG2_AVAILABLE = True
except ImportError:
    PSYCOPG2_AVAILABLE = False
    psycopg2 = None

# Initialize PostgreSQL connection pool
connection_pool = None
PGVECTOR_AVAILABLE = False
PGVECTOR_INIT_ERROR = None

def initialize_pgvector():
    """
    Initialize pgvector extension and create necessary tables/indexes
    Returns: (success: bool, error_message: str or None)
    """
    global connection_pool, PGVECTOR_AVAILABLE, PGVECTOR_INIT_ERROR
    
    if not PSYCOPG2_AVAILABLE:
        PGVECTOR_INIT_ERROR = "psycopg2-binary not installed. Install with: pip install psycopg2-binary"
        return False, PGVECTOR_INIT_ERROR
    
    if not config.DATABASE_URL:
        PGVECTOR_INIT_ERROR = "DATABASE_URL not configured. Set DATABASE_URL in .env file"
        return False, PGVECTOR_INIT_ERROR
    
    try:
        # Parse DATABASE_URL and create connection pool
        connection_pool = ThreadedConnectionPool(1, 10, config.DATABASE_URL)
        
        # Verify pgvector extension exists
        conn = connection_pool.getconn()
        cursor = conn.cursor()
        
        # Check if pgvector extension exists
        cursor.execute("SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'vector');")
        has_vector_extension = cursor.fetchone()[0]
        
        if not has_vector_extension:
            # Try to create the extension (requires superuser privileges)
            try:
                cursor.execute("CREATE EXTENSION IF NOT EXISTS vector;")
                conn.commit()
                print("✅ Created pgvector extension")
            except Exception as ext_error:
                conn.rollback()
                error_msg = f"Failed to create pgvector extension. You may need to run 'CREATE EXTENSION vector;' manually as a database superuser. Error: {ext_error}"
                PGVECTOR_INIT_ERROR = error_msg
                cursor.close()
                connection_pool.putconn(conn)
                connection_pool.closeall()
                connection_pool = None
                return False, error_msg
        
        # Create table if it doesn't exist
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS inquiries (
                id UUID PRIMARY KEY,
                description TEXT NOT NULL,
                embedding vector(384),
                trade_name TEXT,
                country TEXT,
                reporter_type TEXT,
                case_created_on TIMESTAMP,
                dataset_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        # Create index for vector similarity search
        # Note: IVFFlat index requires data. We'll create it conditionally.
        # Check if we have data first
        cursor.execute("SELECT COUNT(*) FROM inquiries WHERE embedding IS NOT NULL;")
        data_count = cursor.fetchone()[0]
        
        if data_count > 0:
            # We have data, create IVFFlat index
            try:
                cursor.execute("DROP INDEX IF EXISTS inquiries_embedding_idx;")
                cursor.execute("""
                    CREATE INDEX inquiries_embedding_idx 
                    ON inquiries USING ivfflat (embedding vector_cosine_ops)
                    WITH (lists = 100);
                """)
                print(f"✅ Created IVFFlat index for {data_count} embeddings")
            except Exception as idx_error:
                print(f"⚠️  IVFFlat index creation failed (will use sequential scan): {idx_error}")
        else:
            # No data yet, index will be created when data is loaded
            print("ℹ️  No embeddings found. IVFFlat index will be created when data is loaded.")
        
        # Create indexes for metadata filtering
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_trade_name ON inquiries(trade_name);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_country ON inquiries(country);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_reporter_type ON inquiries(reporter_type);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_case_created_on ON inquiries(case_created_on);")
        
        # Initialize insights table
        try:
            from backend.services.insight_storage import initialize_insights_table
            insights_success, insights_error = initialize_insights_table()
            if insights_success:
                print("✅ Insights table initialized")
            else:
                print(f"⚠️  Insights table initialization failed: {insights_error}")
        except Exception as e:
            print(f"⚠️  Could not initialize insights table: {e}")
        
        conn.commit()
        cursor.close()
        connection_pool.putconn(conn)
        PGVECTOR_AVAILABLE = True
        PGVECTOR_INIT_ERROR = None
        print("✅ pgvector initialized successfully")
        return True, None
        
    except psycopg2.OperationalError as e:
        error_msg = f"Database connection failed. Check DATABASE_URL. Error: {e}"
        PGVECTOR_INIT_ERROR = error_msg
        if connection_pool:
            try:
                connection_pool.closeall()
            except:
                pass
        connection_pool = None
        return False, error_msg
    except Exception as e:
        error_msg = f"pgvector initialization failed: {e}"
        PGVECTOR_INIT_ERROR = error_msg
        print(f"⚠️  {error_msg}")
        if connection_pool:
            try:
                connection_pool.closeall()
            except:
                pass
        connection_pool = None
        return False, error_msg

# Initialize pgvector on module load
if PSYCOPG2_AVAILABLE and config.DATABASE_URL:
    initialize_pgvector()

# Initialize embedding model
model = None
if SENTENCE_TRANSFORMERS_AVAILABLE:
    try:
        model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
    except Exception as e:
        print(f"Warning: Embedding model initialization failed: {e}")
        model = None

async def generate_and_store_embeddings(inquiries: list[dict]):
    """
    Generate embeddings for inquiries and store in PostgreSQL with pgvector
    """
    if not PGVECTOR_AVAILABLE or not SENTENCE_TRANSFORMERS_AVAILABLE or not inquiries:
        if not PGVECTOR_AVAILABLE:
            print("Warning: pgvector not available, skipping embedding generation")
        elif not SENTENCE_TRANSFORMERS_AVAILABLE:
            print("Warning: sentence-transformers not available, skipping embedding generation")
        return
    
    if not model or not connection_pool:
        print("Warning: Embedding model or database connection not initialized, skipping embedding generation")
        return
    
    conn = None
    try:
        conn = connection_pool.getconn()
        cursor = conn.cursor()
        
        # Extract descriptions
        texts = [inq['description'] for inq in inquiries]
        ids = [inq['id'] for inq in inquiries]
        
        # Generate embeddings
        embeddings = model.encode(texts, show_progress_bar=True)
        
        # Prepare data for batch insert
        for i, inq in enumerate(inquiries):
            # Convert numpy array to list for pgvector
            embedding_list = embeddings[i].tolist()
            
            # Insert or update each record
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
                inq['id'],
                inq['description'],
                str(embedding_list),  # pgvector accepts string representation
                inq.get('trade_name', ''),
                inq.get('country', ''),
                inq.get('reporter_type', ''),
                inq.get('case_created_on'),
                inq.get('dataset_id', '')
            ))
        
        conn.commit()
        
        # Create or recreate IVFFlat index after storing embeddings
        try:
            cursor.execute("SELECT COUNT(*) FROM inquiries WHERE embedding IS NOT NULL;")
            total_count = cursor.fetchone()[0]
            
            if total_count >= 10:  # IVFFlat works better with at least some data
                # Drop existing index if it exists
                cursor.execute("DROP INDEX IF EXISTS inquiries_embedding_idx;")
                # Create IVFFlat index
                cursor.execute("""
                    CREATE INDEX inquiries_embedding_idx 
                    ON inquiries USING ivfflat (embedding vector_cosine_ops)
                    WITH (lists = 100);
                """)
                conn.commit()
                print(f"✅ Created IVFFlat index for {total_count} embeddings")
        except Exception as idx_error:
            # Index creation is optional, don't fail the whole operation
            print(f"⚠️  Could not create IVFFlat index (search will still work): {idx_error}")
            conn.rollback()
            # Re-commit the original transaction
            conn.commit()
        
        cursor.close()
        print(f"✅ Successfully stored {len(inquiries)} embeddings in PostgreSQL")
        
    except Exception as e:
        print(f"Warning: Failed to generate/store embeddings: {e}")
        import traceback
        traceback.print_exc()
        if conn:
            conn.rollback()
    finally:
        if conn:
            connection_pool.putconn(conn)

def get_embedding_model():
    """Get the embedding model instance"""
    return model if SENTENCE_TRANSFORMERS_AVAILABLE else None

def get_connection_pool():
    """Get the PostgreSQL connection pool"""
    return connection_pool if PGVECTOR_AVAILABLE else None

def get_pgvector_status():
    """
    Get pgvector initialization status
    Returns: dict with status information
    """
    return {
        "available": PGVECTOR_AVAILABLE,
        "psycopg2_available": PSYCOPG2_AVAILABLE,
        "sentence_transformers_available": SENTENCE_TRANSFORMERS_AVAILABLE,
        "database_url_configured": bool(config.DATABASE_URL),
        "error": PGVECTOR_INIT_ERROR,
        "model_loaded": model is not None
    }

def reinitialize_pgvector():
    """
    Reinitialize pgvector connection (useful after configuration changes)
    Returns: (success: bool, error_message: str or None)
    """
    global connection_pool, PGVECTOR_AVAILABLE
    if connection_pool:
        try:
            connection_pool.closeall()
        except:
            pass
        connection_pool = None
    PGVECTOR_AVAILABLE = False
    return initialize_pgvector()

