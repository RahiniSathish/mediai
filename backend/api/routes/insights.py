"""
Insights routes
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from backend.services.insight_service import generate_insight_from_query
from backend.services.insight_storage import (
    get_insight_by_id,
    list_insights,
    update_insight_status,
    delete_insight
)

router = APIRouter()

@router.post("/insights/generate")
async def generate_insight(query: str):
    """
    Generate insight from a natural language query
    Automatically saves to database
    """
    try:
        insight = await generate_insight_from_query(query)
        return insight
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Insight generation failed: {str(e)}")

@router.get("/insights/{insight_id}")
async def get_insight(insight_id: str):
    """
    Get insight by ID
    """
    try:
        insight = get_insight_by_id(insight_id)
        if not insight:
            raise HTTPException(status_code=404, detail=f"Insight {insight_id} not found")
        return insight
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve insight: {str(e)}")

@router.get("/insights")
async def list_insights_endpoint(
    category: Optional[str] = Query(None, description="Filter by category (Safety, Commercial, Operational)"),
    status: Optional[str] = Query(None, description="Filter by status (pending_review, approved, rejected, etc.)"),
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0, description="Minimum confidence score"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    sort_by: str = Query("created_at", description="Field to sort by (created_at, confidence_score, title, category)"),
    sort_order: str = Query("DESC", description="Sort order (ASC or DESC)")
):
    """
    List insights with filtering and pagination
    
    Query Parameters:
    - category: Filter by category
    - status: Filter by status
    - min_confidence: Minimum confidence score (0.0 to 1.0)
    - limit: Maximum number of results (1-100, default 50)
    - offset: Offset for pagination (default 0)
    - sort_by: Field to sort by (default: created_at)
    - sort_order: ASC or DESC (default: DESC)
    """
    try:
        result = list_insights(
            category=category,
            status=status,
            min_confidence=min_confidence,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_order=sort_order
        )
        
        if result.get("error"):
            raise HTTPException(status_code=500, detail=result["error"])
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list insights: {str(e)}")

@router.put("/insights/{insight_id}/status")
async def update_insight_status_endpoint(
    insight_id: str,
    status: str = Query(..., description="New status (pending_review, approved, rejected, action_taken, closed)")
):
    """
    Update insight status
    """
    try:
        success, error = update_insight_status(insight_id, status)
        if not success:
            raise HTTPException(status_code=404 if "not found" in str(error).lower() else 500, detail=error)
        return {"success": True, "insight_id": insight_id, "status": status}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update insight status: {str(e)}")

@router.delete("/insights/{insight_id}")
async def delete_insight_endpoint(insight_id: str):
    """
    Delete insight by ID
    """
    try:
        success, error = delete_insight(insight_id)
        if not success:
            raise HTTPException(status_code=404 if "not found" in str(error).lower() else 500, detail=error)
        return {"success": True, "insight_id": insight_id, "message": "Insight deleted"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete insight: {str(e)}")

