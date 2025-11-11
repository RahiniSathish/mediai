"""
Insights routes
"""
from fastapi import APIRouter, HTTPException
from backend.services.insight_service import generate_insight_from_query

router = APIRouter()

@router.post("/insights/generate")
async def generate_insight(query: str):
    """
    Generate insight from a natural language query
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
    # TODO: Implement retrieval
    return {"message": "Not implemented yet", "insight_id": insight_id}

@router.get("/insights")
async def list_insights():
    """
    List all insights
    """
    return {"insights": []}

