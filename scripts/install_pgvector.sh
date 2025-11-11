#!/bin/bash
# Install pgvector for PostgreSQL 15
# Run this script to build and install pgvector from source

set -e

echo "======================================================================"
echo "INSTALLING PGVECTOR FOR POSTGRESQL 15"
echo "======================================================================"

# Check if PostgreSQL 15 is installed
if ! command -v psql &> /dev/null; then
    echo "❌ PostgreSQL not found. Please install PostgreSQL 15 first."
    exit 1
fi

# Check PostgreSQL version
PG_VERSION=$(psql --version | grep -oE '[0-9]+' | head -1)
echo "✅ Found PostgreSQL version: $PG_VERSION"

# Install build dependencies if needed
echo ""
echo "1️⃣  Checking build dependencies..."
if ! command -v make &> /dev/null; then
    echo "   Installing make..."
    xcode-select --install || true
fi

if ! command -v git &> /dev/null; then
    echo "   Installing git..."
    brew install git
fi

# Clone pgvector
echo ""
echo "2️⃣  Cloning pgvector repository..."
cd /tmp
if [ -d "pgvector" ]; then
    echo "   Removing existing pgvector directory..."
    rm -rf pgvector
fi

git clone --branch v0.8.1 https://github.com/pgvector/pgvector.git
cd pgvector

# Build pgvector
echo ""
echo "3️⃣  Building pgvector for PostgreSQL 15..."
PG_CONFIG_PATH="/usr/local/opt/postgresql@15/bin/pg_config"

if [ ! -f "$PG_CONFIG_PATH" ]; then
    echo "   ⚠️  PostgreSQL 15 pg_config not found at: $PG_CONFIG_PATH"
    echo "   Trying to find pg_config..."
    PG_CONFIG_PATH=$(which pg_config)
    if [ -z "$PG_CONFIG_PATH" ]; then
        echo "   ❌ Could not find pg_config"
        echo "   Please install PostgreSQL 15: brew install postgresql@15"
        exit 1
    fi
    echo "   ✅ Found pg_config at: $PG_CONFIG_PATH"
fi

make PG_CONFIG="$PG_CONFIG_PATH"

# Install (requires sudo)
echo ""
echo "4️⃣  Installing pgvector (requires sudo password)..."
sudo make install PG_CONFIG="$PG_CONFIG_PATH"

# Restart PostgreSQL
echo ""
echo "5️⃣  Restarting PostgreSQL..."
brew services restart postgresql@15 || brew services start postgresql@15

# Wait for PostgreSQL to start
echo "   Waiting for PostgreSQL to start..."
sleep 3

# Create extension
echo ""
echo "6️⃣  Creating pgvector extension in database..."
psql -U postgres -d medicalai -c "CREATE EXTENSION IF NOT EXISTS vector;" 2>&1 | grep -v "Password:" || {
    echo "   ⚠️  Extension creation may have failed"
    echo "   Try manually: psql -U postgres -d medicalai -c 'CREATE EXTENSION vector;'"
}

# Verify
echo ""
echo "7️⃣  Verifying installation..."
psql -U postgres -d medicalai -c "SELECT extname, extversion FROM pg_extension WHERE extname = 'vector';" 2>&1 | grep -v "Password:" || {
    echo "   ⚠️  Could not verify extension"
}

echo ""
echo "======================================================================"
echo "INSTALLATION COMPLETE!"
echo "======================================================================"
echo ""
echo "✅ pgvector should now be installed"
echo ""
echo "To verify, run:"
echo "  psql -U postgres -d medicalai -c \"SELECT extname FROM pg_extension WHERE extname = 'vector';\""
echo ""
echo "Or test with Python:"
echo "  python3 -c \"from backend.services.embedding_service import initialize_pgvector; print('✅' if initialize_pgvector()[0] else '❌')\""

