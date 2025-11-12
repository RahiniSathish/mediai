"""
RAG Pipeline - Main orchestrator for hybrid semantic search

Complete RAG pipeline combining:
1. Embedding Generation (Azure OpenAI text-embedding-3-large)
2. Vector Search (pgvector HNSW)
3. Lexical Search (Postgres FTS/BM25)
4. Fusion Layer (Weighted/RRF)
5. Temporal Boost

Pipeline Flow:
Vector Search → Lexical Search → Fusion → Temporal Boost
"""
import logging
from typing import Dict
from backend.core.config import config
from backend.rag.search import semantic_search, expand_query_with_terminology
from backend.rag.embedding import model_dimension
from backend.database.pgvector import (
    PGVECTOR_AVAILABLE,
    get_pgvector_status,
    initialize_pgvector,
    reinitialize_pgvector
)
from backend.database.connection import get_connection_pool

logger = logging.getLogger(__name__)


# Re-export main functions for backward compatibility
async def generate_and_store_embeddings(inquiries: list[dict]):
    """Generate embeddings for inquiries and store in PostgreSQL"""
    # Lazy import to avoid circular dependency
    from backend.database.embedding_store import store_embeddings
    await store_embeddings(inquiries)


def get_terminology_mapper_status() -> Dict:
    """Get status of terminology mapper"""
    return {
        'fallback_available': True,
        'method': 'fallback_dictionary'
    }


def get_search_pipeline_status() -> Dict:
    """Get status of search pipeline components"""
    return {
        'terminology_mapper': get_terminology_mapper_status(),
        'vector_search': {
            'available': PGVECTOR_AVAILABLE,
            'index_type': 'HNSW (with IVFFlat fallback)',
            'embedding_model': 'Azure OpenAI text-embedding-3-large',
            'dimension': model_dimension
        },
        'lexical_search': {
            'available': PGVECTOR_AVAILABLE,
            'method': 'Postgres FTS (GIN index)'
        },
        'fusion': {
            'methods': ['weighted', 'rrf'],
            'default': 'weighted'
        },
        'temporal_boost': {
            'available': True,
            'features': ['recency_boost', 'time_decay', 'spike_detection']
        }
    }
