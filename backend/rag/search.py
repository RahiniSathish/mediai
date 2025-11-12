"""
Search service - Vector, lexical, fusion, and temporal boosting
"""
import logging
import numpy as np
from datetime import datetime
from typing import List, Dict, Optional
from backend.core.config import config
from backend.database.connection import get_connection_pool
from backend.rag.embedding import generate_embeddings
from backend.database.pgvector import PGVECTOR_AVAILABLE

logger = logging.getLogger(__name__)


def _get_symptom_keywords(symptom: str) -> List[str]:
    """Get keywords for a symptom
    
    Note: Azure OpenAI embeddings handle synonyms semantically,
    so we return the symptom itself. The embedding model will
    naturally match related terms.
    """
    return [symptom]


def expand_query_with_terminology(query: str) -> str:
    """
    Expand query with medical terminology synonyms
    
    Note: Azure OpenAI text-embedding-3-large handles synonyms semantically,
    so query expansion is not necessary. The embedding model
    naturally understands medical terminology relationships.
    
    Returns the original query unchanged.
    """
    return query


async def _vector_search(cursor, query: str, filters: Optional[Dict], limit: int) -> List[Dict]:
    """Vector search using pgvector HNSW"""
    # Generate query embedding using Azure OpenAI
    embeddings = await generate_embeddings([query])
    query_embedding = embeddings[0]
    query_embedding_str = str(query_embedding.tolist())
    
    where_conditions = []
    params = []
    if filters:
        for key in ['trade_name', 'country', 'reporter_type']:
            if key in filters and filters[key]:
                where_conditions.append(f"{key} = %s")
                params.append(filters[key])
    
    where_clause = " AND " + " AND ".join(where_conditions) if where_conditions else ""
    
    cursor.execute(f"""
        SELECT id, description, trade_name, country, reporter_type, case_created_on, dataset_id,
               1 - (embedding <=> %s::vector) as similarity,
               embedding <=> %s::vector as distance
        FROM inquiries
        WHERE embedding IS NOT NULL {where_clause}
        ORDER BY embedding <=> %s::vector
        LIMIT %s
    """, [query_embedding_str, query_embedding_str, query_embedding_str, limit] + params)
    
    results = []
    for row in cursor.fetchall():
        results.append({
            'id': str(row[0]),
            'description': row[1] or '',
            'metadata': {
                'trade_name': row[2] or '', 'country': row[3] or '',
                'reporter_type': row[4] or '', 'case_created_on': str(row[5]) if row[5] else '',
                'dataset_id': row[6] or ''
            },
            'distance': float(row[8]) if row[8] else None,
            'semantic_score': float(row[7]) if row[7] else 0.0,
            'vector_rank': len(results) + 1
        })
    
    return results


def _lexical_search(cursor, query: str, filters: Optional[Dict], limit: int) -> List[Dict]:
    """Lexical search using Postgres FTS"""
    where_conditions = []
    params = []
    if filters:
        for key in ['trade_name', 'country', 'reporter_type']:
            if key in filters and filters[key]:
                where_conditions.append(f"{key} = %s")
                params.append(filters[key])
    
    where_clause = " AND " + " AND ".join(where_conditions) if where_conditions else ""
    
    try:
        cursor.execute(f"""
            SELECT id, description, trade_name, country, reporter_type, case_created_on, dataset_id,
                   ts_rank(to_tsvector('english', description), plainto_tsquery('english', %s)) as rank_score
            FROM inquiries
            WHERE to_tsvector('english', description) @@ plainto_tsquery('english', %s)
            {where_clause}
            ORDER BY rank_score DESC
            LIMIT %s
        """, [query, query, limit] + params)
        rows = cursor.fetchall()
    except Exception:
        cursor.execute(f"""
            SELECT id, description, trade_name, country, reporter_type, case_created_on, dataset_id, 1.0 as rank_score
            FROM inquiries
            WHERE description ILIKE %s {where_clause}
            LIMIT %s
        """, [f"%{query}%", limit] + params)
        rows = cursor.fetchall()
    
    results = []
    for row in rows:
        results.append({
            'id': str(row[0]),
            'description': row[1] or '',
            'metadata': {
                'trade_name': row[2] or '', 'country': row[3] or '',
                'reporter_type': row[4] or '', 'case_created_on': str(row[5]) if row[5] else '',
                'dataset_id': row[6] or ''
            },
            'lexical_score': float(row[7]) if row[7] else 0.0,
            'lexical_rank': len(results) + 1
        })
    
    return results


def _weighted_fusion(vector_results: List[Dict], lexical_results: List[Dict],
                    vector_weight: float = 0.7, lexical_weight: float = 0.3, top_k: int = 100) -> List[Dict]:
    """Weighted fusion of vector and lexical results"""
    total_weight = vector_weight + lexical_weight
    if total_weight > 0:
        vector_weight /= total_weight
        lexical_weight /= total_weight
    
    result_map = {}
    for result in vector_results:
        doc_id = result['id']
        if doc_id not in result_map:
            result_map[doc_id] = result.copy()
        result_map[doc_id]['normalized_semantic_score'] = max(0.0, min(1.0, result.get('semantic_score', 0.0)))
    
    for result in lexical_results:
        doc_id = result['id']
        if doc_id not in result_map:
            result_map[doc_id] = result.copy()
        result_map[doc_id]['normalized_lexical_score'] = max(0.0, min(1.0, result.get('lexical_score', 0.0)))
    
    fused_results = []
    for doc_id, result in result_map.items():
        semantic = result.get('normalized_semantic_score', 0.0)
        lexical = result.get('normalized_lexical_score', 0.0)
        result['fused_score'] = (vector_weight * semantic) + (lexical_weight * lexical)
        result['fusion_method'] = 'weighted'
        fused_results.append(result)
    
    fused_results.sort(key=lambda x: x.get('fused_score', 0.0), reverse=True)
    return fused_results[:top_k]


def _reciprocal_rank_fusion(vector_results: List[Dict], lexical_results: List[Dict],
                            k: int = 60, top_k: int = 100) -> List[Dict]:
    """Reciprocal Rank Fusion (RRF)"""
    result_map = {}
    
    for rank, result in enumerate(vector_results, start=1):
        doc_id = result['id']
        if doc_id not in result_map:
            result_map[doc_id] = result.copy()
        result_map[doc_id]['rrf_score'] = result_map[doc_id].get('rrf_score', 0.0) + 1.0 / (k + rank)
        result_map[doc_id]['vector_rank'] = rank
    
    for rank, result in enumerate(lexical_results, start=1):
        doc_id = result['id']
        if doc_id not in result_map:
            result_map[doc_id] = result.copy()
        result_map[doc_id]['rrf_score'] = result_map[doc_id].get('rrf_score', 0.0) + 1.0 / (k + rank)
        result_map[doc_id]['lexical_rank'] = rank
    
    fused_results = list(result_map.values())
    fused_results.sort(key=lambda x: x.get('rrf_score', 0.0), reverse=True)
    
    for result in fused_results:
        result['fused_score'] = result.get('rrf_score', 0.0)
        result['fusion_method'] = 'rrf'
    
    return fused_results[:top_k]


def _apply_temporal_boosting(results: List[Dict]) -> List[Dict]:
    """Apply temporal boosting based on recency"""
    if not results:
        return results
    
    current_date = datetime.now()
    date_counts = {}
    
    for result in results:
        date_str = result.get('metadata', {}).get('case_created_on', '')
        if not date_str:
            continue
        
        try:
            inquiry_date = datetime.fromisoformat(date_str.replace('Z', '+00:00').replace('+00:00', ''))
            if inquiry_date.tzinfo:
                inquiry_date = inquiry_date.replace(tzinfo=None)
            
            days_ago = (current_date - inquiry_date).days
            month_key = inquiry_date.strftime('%Y-%m')
            date_counts[month_key] = date_counts.get(month_key, 0) + 1
            
            current_score = (
                result.get('fused_score') or
                result.get('semantic_score') or 0.0
            )
            
            # Recency boost
            if days_ago <= 30:
                boost = 1.3
            elif days_ago <= 90:
                boost = 1.1
            elif days_ago <= 365:
                boost = 1.0
            elif days_ago <= 730:
                boost = 0.8
            else:
                boost = 0.6
            
            result['final_score'] = current_score * boost
            result['temporal_boost'] = boost
            result['days_ago'] = days_ago
            
        except Exception:
            result['final_score'] = (
                result.get('fused_score') or
                result.get('semantic_score') or 0.0
            )
    
    # Spike detection
    if len(date_counts) >= 3:
        current_month = current_date.strftime('%Y-%m')
        other_counts = [c for m, c in date_counts.items() if m != current_month]
        if other_counts:
            avg_count = np.mean(other_counts)
            current_count = date_counts.get(current_month, 0)
            if current_count > avg_count * 2 and current_count > 5:
                for result in results:
                    date_str = result.get('metadata', {}).get('case_created_on', '')
                    if date_str:
                        try:
                            inquiry_date = datetime.fromisoformat(date_str.replace('Z', '+00:00').replace('+00:00', ''))
                            if inquiry_date.tzinfo:
                                inquiry_date = inquiry_date.replace(tzinfo=None)
                            if inquiry_date.strftime('%Y-%m') == current_month:
                                result['final_score'] = result.get('final_score', 0.0) * 1.2
                                result['in_spike_period'] = True
                        except Exception:
                            pass
    
    results.sort(key=lambda x: x.get('final_score', 0.0), reverse=True)
    return results


async def semantic_search(
    query: str,
    filters: dict = None,
    top_k: int = 20,
    fusion_method: str = 'weighted',
    vector_weight: float = 0.7,
    lexical_weight: float = 0.3,
    use_terminology_expansion: bool = True
) -> List[Dict]:
    """
    Complete hybrid semantic search pipeline
    
    Pipeline: Terminology Expansion → Vector → Lexical → Fusion → Temporal Boost
    
    Args:
        query: Search query string
        filters: Optional filters (trade_name, country, reporter_type, etc.)
        top_k: Number of results to return
        fusion_method: 'weighted' or 'rrf'
        vector_weight: Weight for vector scores (default: 0.7)
        lexical_weight: Weight for lexical scores (default: 0.3)
        use_terminology_expansion: Whether to expand query (default: True)
    
    Returns:
        List of search results with scores and metadata
    """
    if not PGVECTOR_AVAILABLE:
        return [{'id': 'no-embeddings', 'description': 'pgvector not available', 'metadata': {}, 'distance': None}]
    
    connection_pool = get_connection_pool()
    if not connection_pool:
        return [{'id': 'no-connection', 'description': 'Database connection not initialized', 'metadata': {}, 'distance': None}]
    
    if not config.use_azure_embeddings:
        return [{'id': 'no-embeddings', 'description': 'Azure OpenAI embeddings not configured', 'metadata': {}, 'distance': None}]
    
    conn = None
    try:
        conn = connection_pool.getconn()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM inquiries;")
        if cursor.fetchone()[0] == 0:
            return [{'id': 'no-data', 'description': 'No data in database', 'metadata': {}, 'distance': None}]
        
        # Terminology expansion (Azure OpenAI handles synonyms semantically)
        if use_terminology_expansion:
            query = expand_query_with_terminology(query)
        
        candidate_limit = min(top_k * 5, 200)
        
        # Vector search
        vector_results = await _vector_search(cursor, query, filters, candidate_limit)
        
        # Lexical search
        lexical_results = _lexical_search(cursor, query, filters, candidate_limit)
        
        cursor.close()
        
        # Fusion
        if fusion_method == 'rrf':
            fused_results = _reciprocal_rank_fusion(vector_results, lexical_results, top_k=candidate_limit)
        else:
            fused_results = _weighted_fusion(vector_results, lexical_results, vector_weight, lexical_weight, candidate_limit)
        
        # Temporal boost
        fused_results = _apply_temporal_boosting(fused_results)
        
        # Post-processing filters
        if filters and 'countries' in filters and isinstance(filters['countries'], list):
            countries_lower = [c.lower() for c in filters['countries']]
            fused_results = [r for r in fused_results if r.get('metadata', {}).get('country', '').lower() in countries_lower]
        
        if filters and 'symptom' in filters:
            symptom = filters['symptom']
            keywords = _get_symptom_keywords(symptom)
            fused_results = [r for r in fused_results if any(kw in r.get('description', '').lower() for kw in keywords)]
        
        return fused_results[:top_k]
    
    except Exception as e:
        logger.error(f"Search error: {e}")
        import traceback
        traceback.print_exc()
        return []
    finally:
        if conn:
            connection_pool.putconn(conn)

