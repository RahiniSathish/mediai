"""
Insight storage service - Database persistence for insights
"""
import json
import uuid
from datetime import datetime
from typing import Optional, List, Dict
from backend.services.embedding_service import get_connection_pool
from backend.config import config

def initialize_insights_table():
    """
    Create insights table if it doesn't exist
    Returns: (success: bool, error_message: str or None)
    """
    connection_pool = get_connection_pool()
    if not connection_pool:
        return False, "Database connection not available"
    
    try:
        conn = connection_pool.getconn()
        cursor = conn.cursor()
        
        # Create insights table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS insights (
                id UUID PRIMARY KEY,
                title TEXT NOT NULL,
                category TEXT,
                category_details JSONB,
                confidence_score FLOAT,
                confidence TEXT,
                summary TEXT,
                key_findings JSONB,
                recommended_actions JSONB,
                evidence JSONB,
                impact_assessment JSONB,
                priority JSONB,
                status TEXT DEFAULT 'pending_review',
                agents_involved JSONB,
                supporting_cases JSONB,
                evidence_summary TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                query TEXT,
                execution_log JSONB,
                product_comparison_formatted JSONB,
                emerging_trend_formatted JSONB,
                anomalies_formatted JSONB,
                insight_data JSONB
            );
        """)
        
        # Create indexes for efficient querying
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_insights_category ON insights(category);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_insights_status ON insights(status);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_insights_confidence ON insights(confidence_score);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_insights_created_at ON insights(created_at DESC);")
        
        conn.commit()
        cursor.close()
        connection_pool.putconn(conn)
        return True, None
        
    except Exception as e:
        if 'conn' in locals():
            try:
                conn.rollback()
                connection_pool.putconn(conn)
            except:
                pass
        return False, str(e)

def save_insight(insight: dict) -> tuple[bool, Optional[str]]:
    """
    Save insight to database
    
    Args:
        insight: Insight dictionary to save
    
    Returns:
        (success: bool, error_message: str or None)
    """
    connection_pool = get_connection_pool()
    if not connection_pool:
        return False, "Database connection not available"
    
    # Ensure table exists
    success, error = initialize_insights_table()
    if not success:
        return False, f"Failed to initialize table: {error}"
    
    try:
        conn = connection_pool.getconn()
        cursor = conn.cursor()
        
        # Extract fields
        insight_id = insight.get('id') or str(uuid.uuid4())
        
        # Prepare JSONB fields
        def to_jsonb(value):
            if value is None:
                return None
            return json.dumps(value) if not isinstance(value, str) else value
        
        # Insert or update insight
        cursor.execute("""
            INSERT INTO insights (
                id, title, category, category_details, confidence_score, confidence,
                summary, key_findings, recommended_actions, evidence, impact_assessment,
                priority, status, agents_involved, supporting_cases, evidence_summary,
                created_at, updated_at, query, execution_log,
                product_comparison_formatted, emerging_trend_formatted, anomalies_formatted,
                insight_data
            ) VALUES (
                %s, %s, %s, %s::jsonb, %s, %s,
                %s, %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb,
                %s::jsonb, %s, %s::jsonb, %s::jsonb, %s,
                %s, CURRENT_TIMESTAMP, %s, %s::jsonb,
                %s::jsonb, %s::jsonb, %s::jsonb,
                %s::jsonb
            )
            ON CONFLICT (id) DO UPDATE SET
                title = EXCLUDED.title,
                category = EXCLUDED.category,
                category_details = EXCLUDED.category_details,
                confidence_score = EXCLUDED.confidence_score,
                confidence = EXCLUDED.confidence,
                summary = EXCLUDED.summary,
                key_findings = EXCLUDED.key_findings,
                recommended_actions = EXCLUDED.recommended_actions,
                evidence = EXCLUDED.evidence,
                impact_assessment = EXCLUDED.impact_assessment,
                priority = EXCLUDED.priority,
                status = EXCLUDED.status,
                agents_involved = EXCLUDED.agents_involved,
                supporting_cases = EXCLUDED.supporting_cases,
                evidence_summary = EXCLUDED.evidence_summary,
                updated_at = CURRENT_TIMESTAMP,
                query = EXCLUDED.query,
                execution_log = EXCLUDED.execution_log,
                product_comparison_formatted = EXCLUDED.product_comparison_formatted,
                emerging_trend_formatted = EXCLUDED.emerging_trend_formatted,
                anomalies_formatted = EXCLUDED.anomalies_formatted,
                insight_data = EXCLUDED.insight_data
        """, (
            insight_id,
            insight.get('title', ''),
            insight.get('category'),
            to_jsonb(insight.get('category_details')),
            insight.get('confidence_score'),
            insight.get('confidence'),
            insight.get('summary', ''),
            to_jsonb(insight.get('key_findings', [])),
            to_jsonb(insight.get('recommended_actions', [])),
            to_jsonb(insight.get('evidence', {})),
            to_jsonb(insight.get('impact_assessment', {})),
            to_jsonb(insight.get('priority', {})),
            insight.get('status', 'pending_review'),
            to_jsonb(insight.get('agents_involved', [])),
            to_jsonb(insight.get('supporting_cases', [])),
            insight.get('evidence_summary', ''),
            insight.get('created_at') or datetime.now().isoformat(),
            insight.get('query', ''),
            to_jsonb(insight.get('execution_log', [])),
            to_jsonb(insight.get('product_comparison_formatted')),
            to_jsonb(insight.get('emerging_trend_formatted')),
            to_jsonb(insight.get('anomalies_formatted')),
            to_jsonb(insight)  # Store full insight as backup
        ))
        
        conn.commit()
        cursor.close()
        connection_pool.putconn(conn)
        return True, None
        
    except Exception as e:
        if 'conn' in locals():
            try:
                conn.rollback()
                connection_pool.putconn(conn)
            except:
                pass
        return False, str(e)

def get_insight_by_id(insight_id: str) -> Optional[dict]:
    """
    Retrieve insight by ID
    
    Args:
        insight_id: UUID of the insight
    
    Returns:
        Insight dictionary or None if not found
    """
    connection_pool = get_connection_pool()
    if not connection_pool:
        return None
    
    try:
        conn = connection_pool.getconn()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                id, title, category, category_details, confidence_score, confidence,
                summary, key_findings, recommended_actions, evidence, impact_assessment,
                priority, status, agents_involved, supporting_cases, evidence_summary,
                created_at, updated_at, query, execution_log,
                product_comparison_formatted, emerging_trend_formatted, anomalies_formatted,
                insight_data
            FROM insights
            WHERE id = %s
        """, (insight_id,))
        
        row = cursor.fetchone()
        cursor.close()
        connection_pool.putconn(conn)
        
        if not row:
            return None
        
        # Convert row to dictionary
        columns = [
            'id', 'title', 'category', 'category_details', 'confidence_score', 'confidence',
            'summary', 'key_findings', 'recommended_actions', 'evidence', 'impact_assessment',
            'priority', 'status', 'agents_involved', 'supporting_cases', 'evidence_summary',
            'created_at', 'updated_at', 'query', 'execution_log',
            'product_comparison_formatted', 'emerging_trend_formatted', 'anomalies_formatted',
            'insight_data'
        ]
        
        insight = dict(zip(columns, row))
        
        # Parse JSONB fields
        jsonb_fields = ['category_details', 'key_findings', 'recommended_actions', 'evidence',
                        'impact_assessment', 'priority', 'agents_involved', 'supporting_cases',
                        'execution_log', 'product_comparison_formatted', 'emerging_trend_formatted',
                        'anomalies_formatted', 'insight_data']
        
        for field in jsonb_fields:
            if insight.get(field) and isinstance(insight[field], str):
                try:
                    insight[field] = json.loads(insight[field])
                except:
                    pass
        
        # Convert UUID to string
        if insight.get('id'):
            insight['id'] = str(insight['id'])
        
        # Convert timestamps to ISO format
        if insight.get('created_at'):
            insight['created_at'] = insight['created_at'].isoformat() if hasattr(insight['created_at'], 'isoformat') else str(insight['created_at'])
        if insight.get('updated_at'):
            insight['updated_at'] = insight['updated_at'].isoformat() if hasattr(insight['updated_at'], 'isoformat') else str(insight['updated_at'])
        
        return insight
        
    except Exception as e:
        if 'conn' in locals():
            try:
                connection_pool.putconn(conn)
            except:
                pass
        return None

def list_insights(
    category: Optional[str] = None,
    status: Optional[str] = None,
    min_confidence: Optional[float] = None,
    limit: int = 50,
    offset: int = 0,
    sort_by: str = 'created_at',
    sort_order: str = 'DESC'
) -> Dict:
    """
    List insights with filtering and pagination
    
    Args:
        category: Filter by category (Safety, Commercial, Operational)
        status: Filter by status (pending_review, approved, rejected, etc.)
        min_confidence: Minimum confidence score (0.0 to 1.0)
        limit: Maximum number of results
        offset: Offset for pagination
        sort_by: Field to sort by (created_at, confidence_score, etc.)
        sort_order: ASC or DESC
    
    Returns:
        Dictionary with 'insights' list and 'total' count
    """
    connection_pool = get_connection_pool()
    if not connection_pool:
        return {"insights": [], "total": 0, "error": "Database connection not available"}
    
    try:
        conn = connection_pool.getconn()
        cursor = conn.cursor()
        
        # Build WHERE clause
        conditions = []
        params = []
        
        if category:
            conditions.append("category = %s")
            params.append(category)
        
        if status:
            conditions.append("status = %s")
            params.append(status)
        
        if min_confidence is not None:
            conditions.append("confidence_score >= %s")
            params.append(min_confidence)
        
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        
        # Validate sort_by
        allowed_sort_fields = ['created_at', 'updated_at', 'confidence_score', 'title', 'category']
        if sort_by not in allowed_sort_fields:
            sort_by = 'created_at'
        
        # Validate sort_order
        if sort_order.upper() not in ['ASC', 'DESC']:
            sort_order = 'DESC'
        
        # Get total count
        cursor.execute(f"SELECT COUNT(*) FROM insights WHERE {where_clause}", params)
        total = cursor.fetchone()[0]
        
        # Get insights
        query = f"""
            SELECT 
                id, title, category, confidence_score, confidence, summary,
                status, created_at, updated_at
            FROM insights
            WHERE {where_clause}
            ORDER BY {sort_by} {sort_order}
            LIMIT %s OFFSET %s
        """
        
        params.extend([limit, offset])
        cursor.execute(query, params)
        
        rows = cursor.fetchall()
        cursor.close()
        connection_pool.putconn(conn)
        
        # Convert rows to dictionaries
        insights = []
        for row in rows:
            insight = {
                'id': str(row[0]),
                'title': row[1],
                'category': row[2],
                'confidence_score': row[3],
                'confidence': row[4],
                'summary': row[5],
                'status': row[6],
                'created_at': row[7].isoformat() if row[7] and hasattr(row[7], 'isoformat') else str(row[7]) if row[7] else None,
                'updated_at': row[8].isoformat() if row[8] and hasattr(row[8], 'isoformat') else str(row[8]) if row[8] else None
            }
            insights.append(insight)
        
        return {
            "insights": insights,
            "total": total,
            "limit": limit,
            "offset": offset,
            "has_more": (offset + limit) < total
        }
        
    except Exception as e:
        if conn:
            connection_pool.putconn(conn)
        return {"insights": [], "total": 0, "error": str(e)}

def update_insight_status(insight_id: str, status: str) -> tuple[bool, Optional[str]]:
    """
    Update insight status
    
    Args:
        insight_id: UUID of the insight
        status: New status (pending_review, approved, rejected, action_taken, closed)
    
    Returns:
        (success: bool, error_message: str or None)
    """
    connection_pool = get_connection_pool()
    if not connection_pool:
        return False, "Database connection not available"
    
    try:
        conn = connection_pool.getconn()
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE insights
            SET status = %s, updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
        """, (status, insight_id))
        
        if cursor.rowcount == 0:
            conn.rollback()
            cursor.close()
            connection_pool.putconn(conn)
            return False, "Insight not found"
        
        conn.commit()
        cursor.close()
        connection_pool.putconn(conn)
        return True, None
        
    except Exception as e:
        if 'conn' in locals():
            try:
                conn.rollback()
                connection_pool.putconn(conn)
            except:
                pass
        return False, str(e)

def delete_insight(insight_id: str) -> tuple[bool, Optional[str]]:
    """
    Delete insight by ID
    
    Args:
        insight_id: UUID of the insight
    
    Returns:
        (success: bool, error_message: str or None)
    """
    connection_pool = get_connection_pool()
    if not connection_pool:
        return False, "Database connection not available"
    
    try:
        conn = connection_pool.getconn()
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM insights WHERE id = %s", (insight_id,))
        
        if cursor.rowcount == 0:
            conn.rollback()
            cursor.close()
            connection_pool.putconn(conn)
            return False, "Insight not found"
        
        conn.commit()
        cursor.close()
        connection_pool.putconn(conn)
        return True, None
        
    except Exception as e:
        if 'conn' in locals():
            try:
                conn.rollback()
                connection_pool.putconn(conn)
            except:
                pass
        return False, str(e)

# Initialize table on module load
try:
    initialize_insights_table()
except:
    pass  # Will be initialized when first used

