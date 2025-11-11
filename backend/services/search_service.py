"""
Search service - semantic search using pgvector (PostgreSQL)
Implements vector-based semantic search, hybrid search (semantic + metadata),
temporal context awareness, and cross-lingual retrieval (via multilingual embeddings)
"""
from backend.services.embedding_service import get_embedding_model, get_connection_pool, PGVECTOR_AVAILABLE, SENTENCE_TRANSFORMERS_AVAILABLE
from datetime import datetime, timedelta
import numpy as np

def semantic_search(query: str, filters: dict = None, top_k: int = 20) -> list[dict]:
    """
    Perform semantic search across inquiries using pgvector
    """
    if not PGVECTOR_AVAILABLE or not SENTENCE_TRANSFORMERS_AVAILABLE:
        return [{
            'id': 'no-embeddings',
            'description': 'Embeddings not available. Please install: pip install psycopg2-binary sentence-transformers and configure DATABASE_URL',
            'metadata': {},
            'distance': None
        }]
    
    model = get_embedding_model()
    connection_pool = get_connection_pool()
    
    if not model or not connection_pool:
        return [{
            'id': 'no-model',
            'description': 'Embedding model or database connection not initialized',
            'metadata': {},
            'distance': None
        }]
    
    conn = None
    try:
        conn = connection_pool.getconn()
        cursor = conn.cursor()
        
        # Check if table has data
        cursor.execute("SELECT COUNT(*) FROM inquiries;")
        count = cursor.fetchone()[0]
        if count == 0:
            return [{
                'id': 'no-data',
                'description': 'No data in database. Please upload and process data first.',
                'metadata': {},
                'distance': None
            }]
        
        # Generate query embedding
        query_embedding = model.encode([query])[0]
        query_embedding_str = str(query_embedding.tolist())
        
        # Build WHERE clause for filters
        where_conditions = []
        params = []
        
        if filters:
            if 'trade_name' in filters and filters['trade_name']:
                where_conditions.append("trade_name = %s")
                params.append(filters['trade_name'])
            
            if 'country' in filters and filters['country']:
                where_conditions.append("country = %s")
                params.append(filters['country'])
            
            if 'reporter_type' in filters and filters['reporter_type']:
                where_conditions.append("reporter_type = %s")
                params.append(filters['reporter_type'])
        
        where_clause = " AND " + " AND ".join(where_conditions) if where_conditions else ""
        
        # Hybrid Search - Get broader semantic results first
        # Get more results for hybrid ranking (70% semantic, 30% metadata)
        semantic_limit = min(top_k * 3, 100)  # Get 3x for reranking
        
        # Use cosine distance for similarity search
        query_sql = f"""
            SELECT 
                id,
                description,
                trade_name,
                country,
                reporter_type,
                case_created_on,
                dataset_id,
                1 - (embedding <=> %s::vector) as similarity,
                embedding <=> %s::vector as distance
            FROM inquiries
            WHERE embedding IS NOT NULL {where_clause}
            ORDER BY embedding <=> %s::vector
            LIMIT %s
        """
        
        params_list = [query_embedding_str, query_embedding_str, query_embedding_str, semantic_limit] + params
        
        cursor.execute(query_sql, params_list)
        rows = cursor.fetchall()
        
        # Format results
        formatted_results = []
        for row in rows:
            result_item = {
                'id': str(row[0]),
                'description': row[1] or '',
                'metadata': {
                    'trade_name': row[2] or '',
                    'country': row[3] or '',
                    'reporter_type': row[4] or '',
                    'case_created_on': str(row[5]) if row[5] else '',
                    'dataset_id': row[6] or ''
                },
                'distance': float(row[8]) if row[8] else None,
                'semantic_score': float(row[7]) if row[7] else 0.0  # Similarity score
            }
            formatted_results.append(result_item)
        
        cursor.close()
        
        # Hybrid ranking (70% semantic, 30% metadata match)
        formatted_results = _hybrid_rank(formatted_results, filters, query)
        
        # Temporal context awareness - Apply recency boosting
        formatted_results = _apply_temporal_boosting(formatted_results)
        
        # Post-process: Filter by countries list if provided
        if filters and 'countries' in filters and isinstance(filters['countries'], list):
            countries_lower = [c.lower() for c in filters['countries']]
            formatted_results = [
                r for r in formatted_results
                if r.get('metadata', {}).get('country', '').lower() in countries_lower
            ]
        
        # Post-process: Filter by symptom if provided (ensure exact match)
        if filters and 'symptom' in filters:
            symptom = filters['symptom'].lower()
            symptom_keywords = {
                'fatigue': ['fatigue', 'tired', 'exhausted', 'weakness', 'müdigkeit'],
                'dizziness': ['dizziness', 'dizzy', 'vertigo', 'schwindel'],
                'nausea': ['nausea', 'nauseous', 'vomiting', 'übelkeit'],
                'headache': ['headache', 'head pain', 'kopfschmerz'],
                'stomach': ['stomach', 'stomach upset', 'abdominal', 'magen'],
                'allergic': ['allergic', 'allergy', 'reaction', 'allergisch']
            }
            
            # Get keywords for this symptom
            keywords = symptom_keywords.get(symptom, [symptom])
            
            # Filter to only include results with the symptom
            formatted_results = [
                r for r in formatted_results
                if any(keyword in r.get('description', '').lower() for keyword in keywords)
            ]
        
        # Return top_k after hybrid ranking and temporal boosting
        return formatted_results[:top_k]
    except Exception as e:
        print(f"Search error: {e}")
        import traceback
        traceback.print_exc()
        return []
    finally:
        if conn:
            connection_pool.putconn(conn)


def _hybrid_rank(results: list[dict], filters: dict, query: str) -> list[dict]:
    """
    Hybrid ranking - 70% semantic, 30% metadata match
    """
    if not results:
        return results
    
    for result in results:
        semantic_score = result.get('semantic_score', 0.0)
        metadata_score = 0.0
        
        # Calculate metadata match score (30% weight)
        if filters:
            match_count = 0
            total_filters = 0
            
            if 'trade_name' in filters and filters['trade_name']:
                total_filters += 1
                if result.get('metadata', {}).get('trade_name', '').lower() == filters['trade_name'].lower():
                    match_count += 1
            
            if 'country' in filters and filters['country']:
                total_filters += 1
                if result.get('metadata', {}).get('country', '').lower() == filters['country'].lower():
                    match_count += 1
            
            if 'reporter_type' in filters and filters['reporter_type']:
                total_filters += 1
                if result.get('metadata', {}).get('reporter_type', '').lower() == filters['reporter_type'].lower():
                    match_count += 1
            
            if total_filters > 0:
                metadata_score = match_count / total_filters
            else:
                metadata_score = 1.0  # No filters = perfect metadata match
        else:
            metadata_score = 1.0  # No filters = perfect metadata match
        
        # Hybrid score: 70% semantic + 30% metadata
        hybrid_score = (0.7 * semantic_score) + (0.3 * metadata_score)
        result['hybrid_score'] = hybrid_score
    
    # Sort by hybrid score (descending)
    results.sort(key=lambda x: x.get('hybrid_score', 0.0), reverse=True)
    return results


def _apply_temporal_boosting(results: list[dict]) -> list[dict]:
    """
    Temporal context awareness - Recency boosting
    Recent inquiries (last 30 days) get 1.3x boost, last 90 days get 1.1x boost
    """
    if not results:
        return results
    
    current_date = datetime.now()
    
    for result in results:
        date_str = result.get('metadata', {}).get('case_created_on', '')
        if not date_str:
            continue
        
        try:
            inquiry_date = datetime.fromisoformat(date_str.replace('Z', '+00:00').replace('+00:00', ''))
            if inquiry_date.tzinfo:
                inquiry_date = inquiry_date.replace(tzinfo=None)
            
            days_ago = (current_date - inquiry_date).days
            
            # Recency boosting
            if days_ago <= 30:
                boost = 1.3
            elif days_ago <= 90:
                boost = 1.1
            else:
                boost = 1.0
            
            # Apply boost to hybrid score
            current_score = result.get('hybrid_score', 0.0)
            result['hybrid_score'] = current_score * boost
            result['temporal_boost'] = boost
            
        except Exception:
            # If date parsing fails, skip boosting
            pass
    
    # Re-sort by boosted score
    results.sort(key=lambda x: x.get('hybrid_score', 0.0), reverse=True)
    return results

