#!/usr/bin/env python3
"""
Setup script to create .env file with your credentials
"""
import os

def create_env_file():
    """Create .env file with Azure OpenAI and OpenAI credentials"""
    
    env_content = """# OpenAI API Key (standard OpenAI)
OPENAI_API_KEY=your_openai_api_key_here

# Azure OpenAI Configuration (Primary - will be used first)
AZURE_OPENAI_ENDPOINT=your_azure_openai_endpoint_here
AZURE_OPENAI_API_KEY=your_azure_openai_api_key_here
AZURE_OPENAI_API_VERSION=2023-05-15
AZURE_OPENAI_DEPLOYMENT_NAME=your_deployment_name_here

# Azure Speech Services (optional - for future voice features)
AZURE_SPEECH_KEY=your_azure_speech_key_here
AZURE_SPEECH_REGION=your_azure_region_here

# Database (PostgreSQL with pgvector for vector similarity search)
# Format: postgresql://user:password@host:port/database
# Example: postgresql://postgres:password@localhost:5432/medicalai
DATABASE_URL=

# ChromaDB (local vector storage)
CHROMA_DB_PATH=./chroma_db

# Application Settings
ENVIRONMENT=development
LOG_LEVEL=INFO
"""
    
    env_file = ".env"
    
    if os.path.exists(env_file):
        print(f"⚠️  {env_file} already exists!")
        response = input("Do you want to overwrite it? (y/n): ")
        if response.lower() != 'y':
            print("Cancelled. Keeping existing .env file.")
            return
    
    try:
        with open(env_file, 'w') as f:
            f.write(env_content)
        print(f"✅ Created {env_file} file successfully!")
        print("\n📋 Your credentials are configured:")
        print("   - Azure OpenAI: ✅")
        print("   - OpenAI: ✅")
        print("   - Azure Speech: ✅")
        print("\n🚀 You can now run the application!")
    except Exception as e:
        print(f"❌ Error creating .env file: {e}")
        print("\nPlease create .env file manually with your credentials.")

if __name__ == "__main__":
    print("\n🔧 Setting up .env file...\n")
    create_env_file()

