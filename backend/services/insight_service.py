"""
Insight generation service - Now uses Multi-Agent Orchestrator
Implements multi-agent workflow with shared context
"""
from backend.agents.orchestrator import AgentOrchestrator
import uuid
from datetime import datetime

# Initialize orchestrator
orchestrator = AgentOrchestrator()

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
    """
    # Use multi-agent orchestrator
    result = await orchestrator.process_query(query)
    
    # If orchestrator returned an error, create fallback
    if result.get("error") or result.get("status") == "failed":
        return {
            "id": str(uuid.uuid4()),
            "title": "Analysis incomplete",
            "category": "Operational",
            "confidence_score": 0.0,
            "summary": f"Could not complete analysis: {result.get('error', 'Unknown error')}",
            "supporting_cases": [],
            "created_at": datetime.now().isoformat(),
            "status": "pending_review",
            "execution_log": result.get("execution_log", [])
        }
    
    # Ensure required fields exist
    if "id" not in result:
        result["id"] = str(uuid.uuid4())
    if "created_at" not in result:
        result["created_at"] = datetime.now().isoformat()
    if "status" not in result:
        result["status"] = "pending_review"
    
    # Return the synthesized insight from orchestrator
    return result

