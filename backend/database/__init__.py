"""
Database package - Data persistence and management
"""
from backend.database.connection import get_connection_pool, close_connection_pool
from backend.database.insight_store import (
    initialize_insights_table,
    save_insight,
    get_insight_by_id,
    list_insights,
    update_insight_status,
    delete_insight
)
from backend.database.pgvector import (
    initialize_pgvector,
    reinitialize_pgvector,
    get_pgvector_status,
    PGVECTOR_AVAILABLE
)
from backend.database.embedding_store import store_embeddings

# Lazy import to avoid circular dependency
def process_uploaded_file(*args, **kwargs):
    """Lazy import wrapper for process_uploaded_file"""
    from backend.database.data import process_uploaded_file as _process
    return _process(*args, **kwargs)

__all__ = [
    "get_connection_pool",
    "close_connection_pool",
    "initialize_insights_table",
    "save_insight",
    "get_insight_by_id",
    "list_insights",
    "update_insight_status",
    "delete_insight",
    "initialize_pgvector",
    "reinitialize_pgvector",
    "get_pgvector_status",
    "PGVECTOR_AVAILABLE",
    "store_embeddings",
    "process_uploaded_file",
]

