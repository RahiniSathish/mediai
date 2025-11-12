"""
Observability and metrics utilities
"""
import structlog
from typing import Dict, Any
from datetime import datetime

logger = structlog.get_logger()

def log_query_start(query: str, session_id: str = None):
    """Log query start"""
    logger.info("Query started", query=query[:100], session_id=session_id)

def log_query_complete(query: str, duration: float, success: bool, session_id: str = None):
    """Log query completion"""
    logger.info(
        "Query completed",
        query=query[:100],
        duration=duration,
        success=success,
        session_id=session_id
    )

def get_metrics_summary() -> Dict[str, Any]:
    """Get metrics summary"""
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "status": "healthy"
    }

