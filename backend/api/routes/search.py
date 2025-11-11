"""
Search routes
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict
from backend.services.search_service import semantic_search

router = APIRouter()

class SearchRequest(BaseModel):
    query: str
    filters: Optional[dict] = None
    top_k: int = 20

class SearchResponse(BaseModel):
    results: List[dict]
    total: int
    query: str

@router.post("/search", response_model=SearchResponse)
async def search_inquiries(request: SearchRequest):
    """
    Semantic search across inquiries
    """
    try:
        results = semantic_search(
            query=request.query,
            filters=request.filters or {},
            top_k=request.top_k
        )
        return SearchResponse(
            results=results,
            total=len(results),
            query=request.query
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

@router.get("/search/test")
async def test_search():
    """
    Test search endpoint
    """
    return {"message": "Search endpoint is working"}

