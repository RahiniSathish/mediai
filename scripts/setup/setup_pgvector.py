#!/usr/bin/env python3
"""
Database Setup Script for pgvector
Sets up PostgreSQL database with pgvector extension for vector similarity search
"""
import sys
import os
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

def check_postgresql_connection(database_url: str):
    """Check if PostgreSQL connection works"""
    try:
        conn = psycopg2.connect(database_url)
        conn.close()
        return True, None
    except Exception as e:
        return False, str(e)

def setup_pgvector(database_url: str):
    """Setup pgvector extension in PostgreSQL database"""
    print("🔧 Setting up pgvector extension...")
    
    # Check connection
    success, error = check_postgresql_connection(database_url)
    if not success:
        print(f"❌ Database connection failed: {error}")
        print("\nPlease check:")
        print("  1. PostgreSQL is running")
        print("  2. DATABASE_URL is correct")
        print("  3. Database exists")
        return False
    
    print("✅ Database connection successful")
    
    try:
        conn = psycopg2.connect(database_url)
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        # Check if pgvector extension exists
        cursor.execute("SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'vector');")
        has_extension = cursor.fetchone()[0]
        
        if has_extension:
            print("✅ pgvector extension already installed")
        else:
            print("📦 Installing pgvector extension...")
            try:
                cursor.execute("CREATE EXTENSION vector;")
                print("✅ pgvector extension installed successfully")
            except psycopg2.errors.InsufficientPrivilege as e:
                print("❌ Insufficient privileges to create extension")
                print("\nPlease run as database superuser:")
                print("  psql -U postgres -d your_database")
                print("  CREATE EXTENSION vector;")
                cursor.close()
                conn.close()
                return False
            except Exception as e:
                print(f"❌ Failed to install pgvector extension: {e}")
                cursor.close()
                conn.close()
                return False
        
        # Verify extension
        cursor.execute("SELECT extversion FROM pg_extension WHERE extname = 'vector';")
        version = cursor.fetchone()
        if version:
            print(f"✅ pgvector version: {version[0]}")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Setup failed: {e}")
        return False

def create_database_schema(database_url: str):
    """Create database schema (tables and indexes)"""
    print("\n🔧 Creating database schema...")
    
    try:
        conn = psycopg2.connect(database_url)
        cursor = conn.cursor()
        
        # Create table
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
        
        # Create metadata indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_trade_name ON inquiries(trade_name);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_country ON inquiries(country);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_reporter_type ON inquiries(reporter_type);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_case_created_on ON inquiries(case_created_on);")
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print("✅ Database schema created successfully")
        return True
        
    except Exception as e:
        print(f"❌ Schema creation failed: {e}")
        return False

def main():
    """Main setup function"""
    print("="*70)
    print("pgvector Database Setup")
    print("="*70)
    
    # Get DATABASE_URL from environment
    database_url = os.getenv("DATABASE_URL")
    
    if not database_url:
        print("❌ DATABASE_URL not set in environment")
        print("\nPlease set DATABASE_URL in your .env file:")
        print("  DATABASE_URL=postgresql://user:password@localhost:5432/database_name")
        print("\nOr export it:")
        print("  export DATABASE_URL=postgresql://user:password@localhost:5432/database_name")
        return 1
    
    print(f"\n📋 Using database: {database_url.split('@')[-1] if '@' in database_url else 'configured database'}")
    
    # Setup pgvector extension
    if not setup_pgvector(database_url):
        return 1
    
    # Create schema
    if not create_database_schema(database_url):
        return 1
    
    print("\n" + "="*70)
    print("✅ Setup complete!")
    print("="*70)
    print("\nYour database is ready for vector similarity search.")
    print("The application will automatically create the IVFFlat index when you upload data.")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())

