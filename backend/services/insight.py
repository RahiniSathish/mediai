"""
Insight generation service - Uses LangGraph Multi-Agent Orchestrator
Implements LLM-powered multi-agent workflow with state machine orchestration
"""
from backend.agents.langgraph_orchestrator import LangGraphOrchestrator
from backend.database.insight_store import save_insight
import uuid
from datetime import datetime

# Initialize LangGraph orchestrator
orchestrator = LangGraphOrchestrator()

async def generate_insight_from_query(query: str) -> dict:
    """
    Generate insight using multi-agent orchestration system
    Implements coordinated workflow with shared context
    
    Example workflow:
    1. QueryUnderstandingAgent → Parse intent
    2. DataRetrievalAgent → Fetch relevant data  
    3. AnalyticsAgent → Analyze patterns
    4. SafetySignalAgent → Check safety (if needed)
    5. InsightSynthesisAgent → Combine into final insight
    6. Save insight to database
    """
    # Use multi-agent orchestrator
    result = await orchestrator.process_query(query)
    
    # If orchestrator returned an error, create fallback
    if not result.get("success") or result.get("error"):
        fallback_insight = {
            "id": str(uuid.uuid4()),
            "title": "Analysis incomplete",
            "category": "Operational",
            "confidence_score": 0.0,
            "summary": f"Could not complete analysis: {result.get('error', 'Unknown error')}",
            "supporting_cases": [],
            "created_at": datetime.now().isoformat(),
            "status": "pending_review",
            "query": query
        }
        # Try to save even failed insights
        save_insight(fallback_insight)
        return fallback_insight
    
    # Extract insight from result
    insight = result.get("insight", {})
    
    # Ensure required fields exist
    if "id" not in insight:
        insight["id"] = str(uuid.uuid4())
    if "created_at" not in insight:
        insight["created_at"] = datetime.now().isoformat()
    if "status" not in insight:
        insight["status"] = "pending_review"
    if "query" not in insight:
        insight["query"] = query
    
    # Save insight to database
    success, error = save_insight(insight)
    if not success:
        # Log error but don't fail the request
        print(f"⚠️  Failed to save insight to database: {error}")
        # Still return the insight even if save failed
    
    # Return the synthesized insight from orchestrator
    return insight

