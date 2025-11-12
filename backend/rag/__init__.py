"""
RAG Pipeline Module

Unified RAG pipeline using Azure OpenAI embeddings, pgvector, and hybrid search.
"""
from backend.rag.search import semantic_search, expand_query_with_terminology
from backend.rag.embedding import generate_embeddings, model_dimension
from backend.rag.pipeline import (
    generate_and_store_embeddings,
    get_search_pipeline_status,
    get_terminology_mapper_status,
)
from backend.database.connection import get_connection_pool
from backend.database.pgvector import (
    get_pgvector_status,
    initialize_pgvector,
    reinitialize_pgvector,
    PGVECTOR_AVAILABLE,
)

__all__ = [
    # Search service
    'semantic_search',
    'expand_query_with_terminology',
    'get_search_pipeline_status',
    'get_terminology_mapper_status',
    
    # Embedding service
    'generate_embeddings',
    'generate_and_store_embeddings',
    'model_dimension',
    
    # Database/pgvector
    'get_connection_pool',
    'get_pgvector_status',
    'initialize_pgvector',
    'reinitialize_pgvector',
    'PGVECTOR_AVAILABLE',
]
