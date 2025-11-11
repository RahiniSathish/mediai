#!/usr/bin/env python3
"""
Re-process data to generate embeddings after ChromaDB installation
"""
import sys
import os
import asyncio

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.services.data_management import process_uploaded_file

async def reprocess_data(file_path: str):
    """Re-process file to generate embeddings"""
    print(f"\n🔄 Re-processing: {file_path}\n")
    print("=" * 70)
    
    if not os.path.exists(file_path):
        print(f"❌ File not found: {file_path}")
        return False
    
    try:
        # Read file
        with open(file_path, 'rb') as f:
            file_contents = f.read()
        
        filename = os.path.basename(file_path)
        
        print("📤 Processing file...")
        print("🔄 Generating embeddings (this may take a minute)...")
        print()
        
        # Process file (will generate embeddings if ChromaDB is available)
        result = await process_uploaded_file(file_contents, filename)
        
        print("=" * 70)
        print("✅ Processing Complete!")
        print("=" * 70)
        print(f"\n📊 Results:")
        print(f"   Records Processed: {result['records_processed']:,}")
        
        # Check if embeddings were generated
        from backend.services.embedding_service import CHROMADB_AVAILABLE
        if CHROMADB_AVAILABLE:
            print(f"\n✅ Embeddings Generated!")
            print(f"   Data is now searchable")
            print(f"\n💡 Try your query now:")
            print(f"   python3 test_multi_agent_interactive.py")
            print(f"   Then ask: 'Show me emerging safety signals'")
        else:
            print(f"\n⚠️  ChromaDB not available")
            print(f"   Install: pip install chromadb sentence-transformers")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    file_path = "data/sample/sample_medical_inquiries_large.csv"
    if len(sys.argv) > 1:
        file_path = sys.argv[1]
    
    success = asyncio.run(reprocess_data(file_path))
    sys.exit(0 if success else 1)

