"""
Embedding service - generates and stores embeddings using ChromaDB
"""
import os
from backend.config import config

# Try to import ChromaDB and sentence-transformers, make optional
try:
    import chromadb
    # Delay sentence-transformers import to avoid TensorFlow conflicts
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    chromadb = None

# Try to import sentence-transformers separately
try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    SentenceTransformer = None
except Exception as e:
    # Handle TensorFlow/protobuf conflicts
    print(f"Warning: sentence-transformers import failed: {e}")
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    SentenceTransformer = None

# Initialize ChromaDB (if available)
if CHROMADB_AVAILABLE:
    try:
        client = chromadb.PersistentClient(path=config.CHROMA_DB_PATH)
        collection = client.get_or_create_collection(name="inquiries")
    except Exception as e:
        print(f"Warning: ChromaDB initialization failed: {e}")
        CHROMADB_AVAILABLE = False
        collection = None
        client = None
else:
    client = None
    collection = None

# Initialize embedding model (lazy loading to avoid import errors)
model = None
if SENTENCE_TRANSFORMERS_AVAILABLE:
    try:
        model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
    except Exception as e:
        print(f"Warning: Embedding model initialization failed: {e}")
        model = None

async def generate_and_store_embeddings(inquiries: list[dict]):
    """
    Generate embeddings for inquiries and store in ChromaDB
    """
    if not CHROMADB_AVAILABLE or not SENTENCE_TRANSFORMERS_AVAILABLE or not inquiries:
        if not CHROMADB_AVAILABLE:
            print("Warning: ChromaDB not available, skipping embedding generation")
        elif not SENTENCE_TRANSFORMERS_AVAILABLE:
            print("Warning: sentence-transformers not available, skipping embedding generation")
        return
    
    if not model:
        print("Warning: Embedding model not initialized, skipping embedding generation")
        return
    
    try:
        # Extract descriptions
        texts = [inq['description'] for inq in inquiries]
        ids = [inq['id'] for inq in inquiries]
        
        # Generate embeddings
        embeddings = model.encode(texts, show_progress_bar=True)
        
        # Prepare metadata
        metadatas = [
            {
                'trade_name': inq['trade_name'],
                'country': inq['country'],
                'reporter_type': inq['reporter_type'],
                'case_created_on': str(inq['case_created_on']),
                'dataset_id': inq.get('dataset_id', '')
            }
            for inq in inquiries
        ]
        
        # Store in ChromaDB
        collection.add(
            embeddings=embeddings.tolist(),
            documents=texts,
            metadatas=metadatas,
            ids=ids
        )
    except Exception as e:
        print(f"Warning: Failed to generate/store embeddings: {e}")

def get_embedding_model():
    """Get the embedding model instance"""
    return model if CHROMADB_AVAILABLE else None

def get_collection():
    """Get the ChromaDB collection"""
    return collection if CHROMADB_AVAILABLE else None

