# ChromaDB Implementation Guide

## Overview

This document describes how ChromaDB is used in the Medical AI Platform for semantic search, hybrid search, temporal awareness, and cross-lingual retrieval.

## Architecture Decision

**We use ChromaDB directly** (not through LangChain) for the following reasons:

1. **More Control**: Direct access to ChromaDB API allows custom hybrid ranking algorithms
2. **Better Performance**: No wrapper overhead, direct vector operations
3. **Custom Features**: Our 70/30 semantic/metadata weighting and temporal boosting are tightly integrated
4. **Flexibility**: Easier to extend with custom filtering and ranking logic

## Implementation Details

### 1. Semantic Search (Vector-based)

**Model**: `paraphrase-multilingual-MiniLM-L12-v2`
- Multilingual support (English, German, Spanish, French, etc.)
- Clinical terminology understanding
- 384-dimensional embeddings

**Storage**: ChromaDB PersistentClient
- Path: `./chroma_db`
- Collection: `inquiries`
- Persists embeddings, documents, and metadata

**Code Location**: `backend/services/embedding_service.py`

### 2. Hybrid Search (Semantic + Metadata)

**Implementation**: Custom hybrid ranking algorithm
- **70% weight**: Semantic similarity (cosine similarity)
- **30% weight**: Metadata match (product, country, reporter_type)

**Metadata Filtering**:
- ChromaDB `where` clause for exact matches
- Post-processing for complex filters (country lists, symptom keywords)

**Code Location**: `backend/services/search_service.py` → `_hybrid_rank()`

### 3. Temporal Context Awareness

**Recency Boosting**:
- Last 30 days: **1.3x boost**
- Last 90 days: **1.1x boost**
- Older: **1.0x** (no boost)

**Implementation**: Applied after hybrid ranking, re-sorts results

**Code Location**: `backend/services/search_service.py` → `_apply_temporal_boosting()`

### 4. Cross-Lingual Retrieval

**Model**: Multilingual embedding model
- Same vector space for all languages
- "Kopfschmerzen" (German) ≈ "headache" (English) ≈ "dolor de cabeza" (Spanish)

**No Language Detection Needed**: Embeddings handle language automatically

## Comparison with LangChain Approach

| Feature | LangChain + ChromaDB | Our Direct Implementation |
|---------|---------------------|---------------------------|
| Semantic Search | ✅ `Chroma.from_texts()` | ✅ Direct ChromaDB API |
| Metadata Filtering | ✅ `filter` parameter | ✅ Custom `where` clause + post-processing |
| Temporal Boosting | ⚠️ Custom function needed | ✅ Built-in `_apply_temporal_boosting()` |
| Hybrid Ranking | ⚠️ Basic similarity | ✅ Custom 70/30 weighting |
| RAG Integration | ✅ `RetrievalQA` chain | ✅ Multi-agent orchestrator |
| Flexibility | ⚠️ Limited by LangChain API | ✅ Full control |

## Usage Example

```python
from backend.services.search_service import semantic_search

# Semantic search with filters
results = semantic_search(
    query="patients having trouble opening medication containers",
    filters={
        "country": "Germany",
        "trade_name": "Product X"
    },
    top_k=20
)

# Results include:
# - Semantic similarity scores
# - Hybrid scores (70% semantic + 30% metadata)
# - Temporal boost factors
# - Full metadata
```

## Data Flow

```
1. Upload CSV → Data Management Service
2. Generate Embeddings → SentenceTransformer.encode()
3. Store in ChromaDB → collection.add(embeddings, documents, metadatas)
4. Query → semantic_search() → Hybrid ranking → Temporal boosting
5. Return Results → Formatted with scores and metadata
```

## Key Files

- `backend/services/embedding_service.py` - Embedding generation and ChromaDB storage
- `backend/services/search_service.py` - Semantic search, hybrid ranking, temporal boosting
- `backend/agents/data_retrieval.py` - Uses search service for RAG retrieval

## Advantages of Direct ChromaDB

1. **Custom Hybrid Ranking**: 70/30 weighting algorithm
2. **Integrated Temporal Boosting**: Built into search pipeline
3. **Better Performance**: No wrapper overhead
4. **Full Control**: Direct access to ChromaDB features
5. **Easier Debugging**: Direct API calls, no abstraction layer

## Migration to LangChain (Optional)

If you want to use LangChain in the future, you can:

1. Install: `pip install langchain langchain-community`
2. Replace `embedding_service.py` with LangChain's `Chroma.from_texts()`
3. Use `RetrievalQA` chain for RAG

However, our current implementation provides **more features** and **better control** than the basic LangChain approach.

