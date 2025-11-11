"""
Main FastAPI application with advanced features
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from backend.api.routes import upload, search, insights, chat
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

app = FastAPI(title="Medical AI Platform", version="0.2.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(upload.router, prefix="/api/v1", tags=["upload"])
app.include_router(search.router, prefix="/api/v1", tags=["search"])
app.include_router(insights.router, prefix="/api/v1", tags=["insights"])
app.include_router(chat.router, prefix="/api/v1", tags=["chat"])

@app.get("/")
async def root():
    return {
        "message": "Medical AI Platform API",
        "status": "running",
        "version": "0.2.0",
        "features": [
            "LangGraph Multi-Agent Orchestration",
            "LLM-Powered Agents",
            "Structured Tool Calling",
            "Observability & Metrics",
            "State Persistence"
        ]
    }

@app.get("/health")
async def health():
    """Health check endpoint"""
    from backend.services.embedding_service import get_pgvector_status
    from backend.utils.observability import get_metrics_summary
    
    pgvector_status = get_pgvector_status()
    metrics = get_metrics_summary()
    
    return {
        "status": "healthy",
        "pgvector": pgvector_status,
        "metrics": metrics
    }

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

