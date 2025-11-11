#!/usr/bin/env python3
"""
Test pgvector database connection and functionality
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.services.embedding_service import (
    get_pgvector_status,
    PGVECTOR_AVAILABLE,
    get_connection_pool,
    get_embedding_model,
    reinitialize_pgvector
)
from backend.config import config

def test_connection():
    """Test database connection"""
    print("🔍 Testing database connection...")
    
    status = get_pgvector_status()
    
    print("\n📋 Status:")
    print(f"  pgvector available: {'✅' if status['available'] else '❌'}")
    print(f"  psycopg2 installed: {'✅' if status['psycopg2_available'] else '❌'}")
    print(f"  sentence-transformers installed: {'✅' if status['sentence_transformers_available'] else '❌'}")
    print(f"  DATABASE_URL configured: {'✅' if status['database_url_configured'] else '❌'}")
    print(f"  Embedding model loaded: {'✅' if status['model_loaded'] else '❌'}")
    
    if status['error']:
        print(f"\n❌ Error: {status['error']}")
        return False
    
    if not status['available']:
        print("\n⚠️  pgvector is not available. Check the error above.")
        return False
    
    print("\n✅ All checks passed!")
    return True

def test_database_operations():
    """Test basic database operations"""
    print("\n🔍 Testing database operations...")
    
    if not PGVECTOR_AVAILABLE:
        print("❌ pgvector not available, skipping database tests")
        return False
    
    connection_pool = get_connection_pool()
    if not connection_pool:
        print("❌ Connection pool not available")
        return False
    
    try:
        conn = connection_pool.getconn()
        cursor = conn.cursor()
        
        # Test 1: Check table exists
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'inquiries'
            );
        """)
        table_exists = cursor.fetchone()[0]
        print(f"  Table 'inquiries' exists: {'✅' if table_exists else '❌'}")
        
        # Test 2: Check pgvector extension
        cursor.execute("SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'vector');")
        extension_exists = cursor.fetchone()[0]
        print(f"  pgvector extension installed: {'✅' if extension_exists else '❌'}")
        
        # Test 3: Count records
        cursor.execute("SELECT COUNT(*) FROM inquiries;")
        count = cursor.fetchone()[0]
        print(f"  Records in database: {count}")
        
        # Test 4: Count embeddings
        cursor.execute("SELECT COUNT(*) FROM inquiries WHERE embedding IS NOT NULL;")
        embedding_count = cursor.fetchone()[0]
        print(f"  Embeddings stored: {embedding_count}")
        
        cursor.close()
        connection_pool.putconn(conn)
        
        print("\n✅ Database operations test passed!")
        return True
        
    except Exception as e:
        print(f"\n❌ Database operations test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_embedding_generation():
    """Test embedding generation"""
    print("\n🔍 Testing embedding generation...")
    
    model = get_embedding_model()
    if not model:
        print("❌ Embedding model not available")
        return False
    
    try:
        # Test embedding generation
        test_text = "This is a test medical inquiry about patient symptoms"
        embedding = model.encode([test_text])[0]
        
        print(f"  Embedding dimension: {len(embedding)}")
        print(f"  Embedding sample (first 5 values): {embedding[:5]}")
        print("\n✅ Embedding generation test passed!")
        return True
        
    except Exception as e:
        print(f"\n❌ Embedding generation test failed: {e}")
        return False

def test_vector_search():
    """Test vector similarity search"""
    print("\n🔍 Testing vector similarity search...")
    
    if not PGVECTOR_AVAILABLE:
        print("❌ pgvector not available, skipping search test")
        return False
    
    connection_pool = get_connection_pool()
    if not connection_pool:
        print("❌ Connection pool not available")
        return False
    
    model = get_embedding_model()
    if not model:
        print("❌ Embedding model not available")
        return False
    
    try:
        conn = connection_pool.getconn()
        cursor = conn.cursor()
        
        # Check if we have any embeddings
        cursor.execute("SELECT COUNT(*) FROM inquiries WHERE embedding IS NOT NULL;")
        count = cursor.fetchone()[0]
        
        if count == 0:
            print("  ⚠️  No embeddings in database. Upload data first to test search.")
            cursor.close()
            connection_pool.putconn(conn)
            return True
        
        # Test search query
        test_query = "patient reports headache"
        query_embedding = model.encode([test_query])[0]
        query_embedding_str = str(query_embedding.tolist())
        
        cursor.execute("""
            SELECT 
                id,
                description,
                1 - (embedding <=> %s::vector) as similarity
            FROM inquiries
            WHERE embedding IS NOT NULL
            ORDER BY embedding <=> %s::vector
            LIMIT 5
        """, (query_embedding_str, query_embedding_str))
        
        results = cursor.fetchall()
        print(f"  Found {len(results)} similar inquiries")
        
        if results:
            print("\n  Top matches:")
            for i, (id, desc, sim) in enumerate(results[:3], 1):
                desc_short = desc[:60] + "..." if len(desc) > 60 else desc
                print(f"    {i}. Similarity: {sim:.4f} | {desc_short}")
        
        cursor.close()
        connection_pool.putconn(conn)
        
        print("\n✅ Vector search test passed!")
        return True
        
    except Exception as e:
        print(f"\n❌ Vector search test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests"""
    print("="*70)
    print("pgvector Database Test")
    print("="*70)
    
    # Test 1: Connection
    if not test_connection():
        print("\n❌ Connection test failed. Please check your configuration.")
        return 1
    
    # Test 2: Database operations
    if not test_database_operations():
        print("\n❌ Database operations test failed.")
        return 1
    
    # Test 3: Embedding generation
    if not test_embedding_generation():
        print("\n❌ Embedding generation test failed.")
        return 1
    
    # Test 4: Vector search
    if not test_vector_search():
        print("\n❌ Vector search test failed.")
        return 1
    
    print("\n" + "="*70)
    print("✅ All tests passed!")
    print("="*70)
    print("\nYour pgvector setup is working correctly.")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())

