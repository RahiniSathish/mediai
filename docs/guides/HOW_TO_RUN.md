# How to Run the MedicalAI Platform

This guide will help you set up and run the MedicalAI platform from scratch.

## Prerequisites

- Python 3.8 or higher
- PostgreSQL 12+ (optional, for database features)
- Git

## Quick Start

### 1. Clone the Repository

```bash
git clone <repository-url>
cd MedicalAI
```

### 2. Create Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root:

```env
# Azure OpenAI (Primary - will be used first)
AZURE_OPENAI_ENDPOINT=your_azure_openai_endpoint_here
AZURE_OPENAI_API_KEY=your_azure_openai_api_key_here
AZURE_OPENAI_API_VERSION=2023-05-15
AZURE_OPENAI_DEPLOYMENT_NAME=your_deployment_name_here

# OpenAI (Fallback)
OPENAI_API_KEY=your_openai_api_key_here

# Azure Speech (Optional)
AZURE_SPEECH_KEY=your_azure_speech_key_here
AZURE_SPEECH_REGION=your_azure_region_here

# Database (PostgreSQL with pgvector)
DATABASE_URL=postgresql://user:password@host:port/database

# ChromaDB (local vector storage)
CHROMA_DB_PATH=./chroma_db

# Application Settings
ENVIRONMENT=development
LOG_LEVEL=INFO
```

**Or use the setup script:**

```bash
python3 scripts/setup/setup_env.py
```

Then edit the `.env` file and add your actual API keys.

### 5. Start the Backend Server

```bash
# Option 1: Using the script
python3 scripts/server/run_backend.py

# Option 2: Direct uvicorn command
uvicorn backend.main:app --reload
```

The backend will start on `http://localhost:8000`

### 6. (Optional) Start the Frontend

If you have a Streamlit frontend:

```bash
streamlit run frontend/app.py
```

Or use the start script:

```bash
bash scripts/server/start_all.sh
```

## API Endpoints

Once the backend is running, you can access:

- **Health Check**: `http://localhost:8000/health`
- **API Docs**: `http://localhost:8000/docs`
- **Chat Endpoint**: `http://localhost:8000/api/chat`
- **Search Endpoint**: `http://localhost:8000/api/search`
- **Insights Endpoint**: `http://localhost:8000/api/insights`

## Database Setup (Optional)

If you want to use PostgreSQL with pgvector:

1. Install PostgreSQL and pgvector (see `docs/guides/PGVECTOR_SETUP.md`)
2. Update `DATABASE_URL` in your `.env` file
3. Run the setup script:

```bash
python3 scripts/setup/setup_pgvector.py
```

## Troubleshooting

See `docs/guides/TROUBLESHOOTING.md` for common issues and solutions.

## Development

### Running Tests

```bash
pytest tests/
```

### Code Structure

- `backend/` - Backend API and services
- `backend/agents/` - LangGraph agents
- `backend/api/routes/` - API route handlers
- `backend/services/` - Business logic services
- `docs/` - Documentation
- `scripts/` - Utility scripts

## Additional Resources

- Architecture: `docs/architecture/ARCHITECTURE.md`
- Agent Usage: `docs/guides/AGENT_USAGE.md`
- Database Setup: `docs/guides/DATABASE_SETUP.md`
