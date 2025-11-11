#!/usr/bin/env python3
"""
Upload and Process Data - Prepares data for multi-agent system
"""
import sys
import os
import asyncio

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.services.data_management import process_uploaded_file

async def upload_and_process(file_path: str):
    """Upload and process CSV file"""
    print(f"\n📁 Processing: {file_path}\n")
    print("=" * 70)
    
    if not os.path.exists(file_path):
        print(f"❌ File not found: {file_path}")
        return False
    
    try:
        # Read file
        with open(file_path, 'rb') as f:
            file_contents = f.read()
        
        filename = os.path.basename(file_path)
        
        print("📤 Uploading file...")
        print(f"   File: {filename}")
        print(f"   Size: {len(file_contents) / 1024:.2f} KB")
        print()
        
        # Process file
        result = await process_uploaded_file(file_contents, filename)
        
        print("=" * 70)
        print("✅ Upload Successful!")
        print("=" * 70)
        print(f"\n📊 Results:")
        print(f"   Dataset ID: {result['dataset_id']}")
        print(f"   Records Processed: {result['records_processed']:,}")
        print(f"   Original Rows: {result['original_rows']:,}")
        print(f"   Cleaned Rows: {result['cleaned_rows']:,}")
        print(f"   Duplicates Removed: {result['duplicates_removed']:,}")
        print(f"   PII Redactions: {result['pii_redactions']:,}")
        
        # Check if embeddings were generated
        if result.get('records_processed', 0) > 0:
            print(f"\n💡 Next Steps:")
            print(f"   1. Embeddings should be generated automatically")
            print(f"   2. Try your query again: 'Show me emerging safety signals'")
            print(f"   3. Or test: python3 test_multi_agent_interactive.py")
        else:
            print(f"\n⚠️  Warning: No records processed")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    if len(sys.argv) > 1:
        file_path = sys.argv[1]
    else:
        # Try to find the large CSV file
        possible_paths = [
            "data/sample/sample_medical_inquiries_large.csv",
            "data/sample/sample_inquiries.csv"
        ]
        
        file_path = None
        for path in possible_paths:
            if os.path.exists(path):
                file_path = path
                break
        
        if not file_path:
            print("❌ No file found!")
            print("\nUsage: python3 upload_data.py <path_to_csv_file>")
            print("\nOr use: python3 scripts/data/upload_data.py data/sample/sample_medical_inquiries_large.csv")
            sys.exit(1)
    
    success = asyncio.run(upload_and_process(file_path))
    sys.exit(0 if success else 1)

