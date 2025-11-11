# Database Connection Configuration Guide

## Current Status

❌ **DATABASE_URL is NOT configured**

The database connection is required for:
- ✅ Insight storage and retrieval
- ✅ Vector embeddings (pgvector)
- ✅ Inquiry data storage

---

## How to Configure Database Connection

### Step 1: Create/Update .env File

Create a `.env` file in the project root (`/Users/apple/Documents/MedicalAI/.env`) if it doesn't exist.

### Step 2: Add DATABASE_URL

Add the following line to your `.env` file:

```bash
DATABASE_URL=postgresql://username:password@host:port/database_name
```

**Example**:
```bash
# Local PostgreSQL
DATABASE_URL=postgresql://postgres:password@localhost:5432/medicalai

# Remote PostgreSQL
DATABASE_URL=postgresql://user:pass@db.example.com:5432/medicalai

# With SSL
DATABASE_URL=postgresql://user:pass@host:5432/db?sslmode=require
```

### Step 3: Verify Configuration

Run the check script:
```bash
python3 -c "from backend.config import config; print('✅ Configured' if config.DATABASE_URL else '❌ Not configured')"
```

---

## Database Setup Requirements

### PostgreSQL Version
- PostgreSQL 12+ required
- pgvector extension required

### pgvector Extension

The pgvector extension must be installed in your PostgreSQL database:

```sql
-- Connect to your database
psql -U postgres -d your_database

-- Install pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;
```

### Database Schema

The following tables will be created automatically:
- `inquiries` - For inquiry data and embeddings
- `insights` - For insight storage

---

## Quick Setup Options

### Option 1: Local PostgreSQL

1. Install PostgreSQL:
   ```bash
   # macOS
   brew install postgresql
   brew services start postgresql
   
   # Ubuntu/Debian
   sudo apt-get install postgresql postgresql-contrib
   sudo systemctl start postgresql
   ```

2. Create database:
   ```bash
   createdb medicalai
   ```

3. Install pgvector:
   ```bash
   # macOS
   brew install pgvector
   
   # Or use Docker (see Option 2)
   ```

4. Add to .env:
   ```bash
   DATABASE_URL=postgresql://postgres@localhost:5432/medicalai
   ```

### Option 2: Docker PostgreSQL with pgvector

1. Run PostgreSQL with pgvector:
   ```bash
   docker run -d \
     --name medicalai-db \
     -e POSTGRES_PASSWORD=password \
     -e POSTGRES_DB=medicalai \
     -p 5432:5432 \
     pgvector/pgvector:pg16
   ```

2. Add to .env:
   ```bash
   DATABASE_URL=postgresql://postgres:password@localhost:5432/medicalai
   ```

### Option 3: Cloud PostgreSQL

**Supabase** (Free tier available):
1. Create project at https://supabase.com
2. Get connection string from Settings > Database
3. Add to .env

**Neon** (Free tier available):
1. Create project at https://neon.tech
2. Get connection string from dashboard
3. Add to .env

**AWS RDS / Azure Database**:
1. Create PostgreSQL instance
2. Enable pgvector extension
3. Get connection string
4. Add to .env

---

## Verification

After configuring DATABASE_URL, verify the connection:

```bash
python3 << 'EOF'
from backend.config import config
from backend.services.embedding_service import get_pgvector_status, get_connection_pool

print("Checking database connection...")
if config.DATABASE_URL:
    print(f"✅ DATABASE_URL configured")
    status = get_pgvector_status()
    if status.get('available'):
        print("✅ Database connection successful")
    else:
        print(f"❌ Connection failed: {status.get('error')}")
else:
    print("❌ DATABASE_URL not configured")
EOF
```

---

## Troubleshooting

### Error: "DATABASE_URL not configured"
- ✅ Check `.env` file exists in project root
- ✅ Verify `DATABASE_URL=...` line is present
- ✅ Restart application after adding DATABASE_URL

### Error: "psycopg2-binary not installed"
```bash
pip install psycopg2-binary
```

### Error: "Failed to create pgvector extension"
- Run as database superuser:
  ```sql
  CREATE EXTENSION vector;
  ```

### Error: "Connection refused"
- Check PostgreSQL is running
- Verify host/port are correct
- Check firewall settings

### Error: "Authentication failed"
- Verify username/password
- Check database user permissions

---

## Current Configuration Status

Based on the check:
- ❌ DATABASE_URL: Not configured
- ❌ Connection pool: Not available
- ❌ pgvector: Not initialized

**Action Required**: Add `DATABASE_URL` to `.env` file

---

*Last updated: 2025-01-11*

