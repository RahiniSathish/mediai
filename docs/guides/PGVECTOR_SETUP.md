# pgvector Setup Guide

This guide explains how to set up PostgreSQL with pgvector extension for vector similarity search.

## Overview

pgvector is a PostgreSQL extension that enables efficient vector similarity search using cosine distance. It's used for semantic search across medical inquiries.

## Prerequisites

1. **PostgreSQL 11+** installed and running
2. **Python dependencies** installed:
   ```bash
   pip install psycopg2-binary sentence-transformers
   ```

## Installation Steps

### Option 1: Using Docker (Recommended)

1. **Start PostgreSQL with pgvector**:
   ```bash
   docker run -d \
     --name postgres-pgvector \
     -e POSTGRES_PASSWORD=yourpassword \
     -e POSTGRES_DB=medicalai \
     -p 5432:5432 \
     pgvector/pgvector:pg16
   ```

2. **Set DATABASE_URL** in `.env`:
   ```
   DATABASE_URL=postgresql://postgres:yourpassword@localhost:5432/medicalai
   ```

3. **Run setup script**:
   ```bash
   python3 scripts/setup/setup_pgvector.py
   ```

### Option 2: Manual Installation

1. **Install PostgreSQL** (if not already installed):
   - macOS: `brew install postgresql@16`
   - Ubuntu: `sudo apt-get install postgresql-16`
   - Windows: Download from [postgresql.org](https://www.postgresql.org/download/)

2. **Install pgvector extension**:
   ```bash
   # Clone pgvector repository
   git clone --branch v0.5.1 https://github.com/pgvector/pgvector.git
   cd pgvector
   
   # Build and install
   make
   sudo make install
   ```

3. **Create database**:
   ```bash
   createdb medicalai
   ```

4. **Enable pgvector extension**:
   ```bash
   psql medicalai
   ```
   Then in psql:
   ```sql
   CREATE EXTENSION vector;
   \q
   ```

5. **Set DATABASE_URL** in `.env`:
   ```
   DATABASE_URL=postgresql://username:password@localhost:5432/medicalai
   ```

6. **Run setup script**:
   ```bash
   python3 scripts/setup/setup_pgvector.py
   ```

## Verification

Test your setup:

```bash
python3 scripts/setup/test_pgvector.py
```

This will verify:
- ✅ Database connection
- ✅ pgvector extension installation
- ✅ Table creation
- ✅ Embedding generation
- ✅ Vector similarity search

## Health Check

Check pgvector status via API:

```bash
curl http://localhost:8000/health
```

Response includes pgvector status:
```json
{
  "status": "healthy",
  "pgvector": {
    "available": true,
    "psycopg2_available": true,
    "sentence_transformers_available": true,
    "database_url_configured": true,
    "error": null,
    "model_loaded": true
  }
}
```

## Database Schema

The setup creates the following table:

```sql
CREATE TABLE inquiries (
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
```

**Indexes:**
- `inquiries_embedding_idx`: IVFFlat index for vector similarity search (created automatically when data is loaded)
- `idx_trade_name`: Index for product filtering
- `idx_country`: Index for country filtering
- `idx_reporter_type`: Index for reporter type filtering
- `idx_case_created_on`: Index for temporal queries

## Troubleshooting

### Error: "pgvector extension not found"

**Solution**: Install pgvector extension in PostgreSQL:
```sql
CREATE EXTENSION vector;
```

If you don't have superuser privileges, ask your database administrator to run this.

### Error: "Database connection failed"

**Check:**
1. PostgreSQL is running: `pg_isready`
2. DATABASE_URL is correct in `.env`
3. Database exists: `psql -l`
4. User has permissions

### Error: "IVFFlat index creation failed"

**Note**: IVFFlat index requires data. It will be created automatically when you upload data with at least 10 embeddings.

### Performance Issues

- **IVFFlat index**: Created automatically when data is loaded
- **Index lists**: Default is 100. For large datasets (>1M vectors), consider increasing:
  ```sql
  CREATE INDEX inquiries_embedding_idx 
  ON inquiries USING ivfflat (embedding vector_cosine_ops)
  WITH (lists = 1000);
  ```

## Configuration

### DATABASE_URL Format

```
postgresql://[user[:password]@][host][:port][/database]
```

Examples:
- Local: `postgresql://postgres:password@localhost:5432/medicalai`
- Remote: `postgresql://user:pass@example.com:5432/medicalai`
- SSL: `postgresql://user:pass@example.com:5432/medicalai?sslmode=require`

### Connection Pool Settings

Default pool size: 1-10 connections. Adjust in `embedding_service.py`:
```python
connection_pool = ThreadedConnectionPool(1, 10, config.DATABASE_URL)
```

## Usage

Once set up, pgvector is used automatically:

1. **Upload data**: Embeddings are generated and stored automatically
2. **Search**: Semantic search uses pgvector for similarity search
3. **Hybrid search**: Combines vector similarity with metadata filtering

## Additional Resources

- [pgvector GitHub](https://github.com/pgvector/pgvector)
- [pgvector Documentation](https://github.com/pgvector/pgvector#readme)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)

