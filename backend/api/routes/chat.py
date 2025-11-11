"""
Chat routes with conversation context support
"""
from fastapi import APIRouter, HTTPException, Body
from typing import Optional, Dict, List
from datetime import datetime
from backend.services.insight_service import generate_insight_from_query
from backend.services.conversation_service import ConversationContext
from backend.services.proactive_suggestions_service import generate_proactive_suggestions, get_quick_actions
from backend.services.nl_conversion_service import detect_chart_type, generate_analytics_request
from backend.services.clarification_service import detect_ambiguous_query, generate_follow_up_options
from backend.services.explain_why_service import build_explanation
from backend.agents.base_agent import AgentContext

router = APIRouter()

# In-memory conversation storage (in production, use Redis or database)
conversations: Dict[str, ConversationContext] = {}

@router.post("/chat/query")
async def chat_query(
    query: str = Body(..., embed=True),
    session_id: Optional[str] = Body(None, embed=True),
    user_role: Optional[str] = Body(None, embed=True)
):
    """
    Handle chat query with conversation context
    """
    try:
        # Get or create conversation context
        if session_id and session_id in conversations:
            context = conversations[session_id]
        else:
            context = ConversationContext()
            session_id = context.session_id
            conversations[session_id] = context
        
        # Resolve references in query
        resolved_query = context.resolve_reference(query)
        
        # Check if query is ambiguous and needs clarification
        # First, generate a preliminary insight to check for ambiguity
        preliminary_insight = await generate_insight_from_query(resolved_query)
        
        # Check for ambiguity
        clarification = await detect_ambiguous_query(query, preliminary_insight)
        
        # If clarification needed, return clarifying questions
        if clarification:
            return {
                "session_id": session_id,
                "needs_clarification": True,
                "clarification": clarification,
                "preliminary_insight": preliminary_insight  # Include preliminary for context
            }
        
        # Query is clear, proceed with full insight generation
        insight = preliminary_insight
        
        # Add exchange to conversation history
        context.add_exchange(query, {
            "intent": insight.get("category", "general"),
            "entities": {},
            "analysis_type": insight.get("category", ""),
            "title": insight.get("title", ""),
            **insight
        })
        
        # Generate follow-up suggestions (text format)
        follow_ups = context.get_follow_up_suggestions({
            "analysis_type": insight.get("category", ""),
            "geographic": bool(insight.get("evidence", {}).get("supporting_cases")),
            "temporal": bool(insight.get("execution_log", []))
        })
        
        # Generate follow-up options (structured format for buttons)
        follow_up_options = context.get_follow_up_options({
            "analysis_type": insight.get("category", ""),
            "geographic": bool(insight.get("evidence", {}).get("supporting_cases")),
            "temporal": bool(insight.get("execution_log", [])),
            "products": context.last_products,
            "countries": context.last_countries
        })
        
        # Detect chart type
        chart_type = detect_chart_type(
            query,
            insight.get("category", ""),
            {
                "geographic": bool(insight.get("evidence", {}).get("supporting_cases")),
                "products": context.last_products if context.current_focus else []
            }
        )
        
        # Generate analytics request
        entities = context.current_focus.get("products", []) if context.current_focus else []
        analytics_request = generate_analytics_request(
            query,
            insight.get("category", ""),
            {"products": entities}
        )
        analytics_request["visualization"]["chart_type"] = chart_type
        
        # Build comprehensive explanation for "Explain Why"
        # Reconstruct AgentContext from insight for explanation
        explanation_context = _reconstruct_context_from_insight(insight, resolved_query)
        
        # Build full explanation
        explanation = build_explanation(
            insight=insight,
            context=explanation_context,
            execution_log=insight.get("execution_log", [])
        )
        
        # Also build simple reasoning chain for backward compatibility
        reasoning_chain = []
        if insight.get("execution_log"):
            for step in insight["execution_log"]:
                reasoning_chain.append({
                    "step": step.get("step"),
                    "agent": step.get("agent"),
                    "action": _describe_action(step),
                    "status": step.get("status")
                })
        
        # Generate context-based proactive suggestions based on current insight
        proactive_suggestions = generate_proactive_suggestions(
            user_role=user_role,
            recent_queries=[h["user"] for h in context.history[-3:]] if context.history else [],
            conversation_context={
                "current_focus": context.current_focus,
                "mentioned_entities": list(context.mentioned_entities)
            },
            current_insight=insight
        )
        
        return {
            "session_id": session_id,
            "insight": insight,
            "follow_up_suggestions": follow_ups,
            "follow_up_options": follow_up_options,  # Structured options for buttons
            "proactive_suggestions": proactive_suggestions,  # Context-based proactive suggestions
            "chart_type": chart_type,
            "analytics_request": analytics_request,
            "reasoning_chain": reasoning_chain,  # Simple format for backward compatibility
            "explanation": explanation,  # Comprehensive explanation
            "conversation_context": {
                "current_focus": context.current_focus,
                "mentioned_entities": list(context.mentioned_entities)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat query failed: {str(e)}")

@router.get("/chat/suggestions")
async def get_suggestions(
    session_id: Optional[str] = None,
    user_role: Optional[str] = None
):
    """
    Get proactive insight suggestions
    """
    try:
        recent_queries = []
        if session_id and session_id in conversations:
            context = conversations[session_id]
            recent_queries = [h["user"] for h in context.history[-5:]]
        
        hour = datetime.now().hour
        time_of_day = "morning" if hour < 12 else "afternoon"
        
        suggestions = generate_proactive_suggestions(
            user_role=user_role,
            recent_queries=recent_queries,
            time_of_day=time_of_day,
            conversation_context={
                "current_focus": context.current_focus if session_id and session_id in conversations else None,
                "mentioned_entities": list(context.mentioned_entities) if session_id and session_id in conversations else []
            } if session_id and session_id in conversations else None,
            current_insight=None  # Could pass last insight if available
        )
        
        return {
            "suggestions": suggestions,
            "quick_actions": get_quick_actions(user_role, recent_queries)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get suggestions: {str(e)}")

@router.get("/chat/explain/{insight_id}")
async def explain_why(insight_id: str, session_id: Optional[str] = None):
    """
    Explain why an insight was generated
    Provides comprehensive explanation with reasoning chain, confidence decomposition,
    alternative explanations, and what would change assessment
    """
    # In production, fetch insight from database using insight_id
    # For now, get from conversation context if available
    if session_id and session_id in conversations:
        context = conversations[session_id]
        # Get last insight from conversation history
        if context.history:
            last_exchange = context.history[-1]
            insight = last_exchange.get("bot", {})
            
            if insight.get("id") == insight_id or not insight_id:
                # Reconstruct context
                explanation_context = _reconstruct_context_from_insight(insight, context.history[-1].get("user", ""))
                
                # Build explanation
                explanation = build_explanation(
                    insight=insight,
                    context=explanation_context,
                    execution_log=insight.get("execution_log", [])
                )
                
                return {
                    "insight_id": insight_id,
                    "explanation": explanation
                }
    
    # Fallback: return structure even if insight not found
    return {
        "insight_id": insight_id,
        "explanation": {
            "reasoning_chain": [],
            "confidence_decomposition": {},
            "alternative_explanations": [],
            "what_would_change": []
        },
        "message": "Insight not found in current session. Please query again to generate explanation."
    }

def _reconstruct_context_from_insight(insight: Dict, query: str) -> AgentContext:
    """
    Reconstruct AgentContext from insight data for explanation generation
    """
    context = AgentContext(query=query)
    
    # Reconstruct retrieved_data from evidence
    if insight.get("evidence", {}).get("supporting_cases"):
        context.retrieved_data = insight["evidence"]["supporting_cases"]
    
    # Reconstruct analytics_results from insight data
    analytics_results = {}
    
    # Extract temporal data
    if "temporal" in str(insight.get("key_findings", [])):
        analytics_results["temporal"] = {
            "trend": "increasing" if "increase" in str(insight.get("summary", "")).lower() else "stable",
            "change": insight.get("summary", "").split("%")[0] + "%" if "%" in insight.get("summary", "") else None
        }
    
    # Extract geographic data
    if "geographic" in str(insight.get("key_findings", [])):
        analytics_results["geographic"] = {
            "concentrations": {}
        }
    
    # Extract demographic data
    if "demographic" in str(insight.get("key_findings", [])).lower():
        analytics_results["demographic_patterns"] = {
            "reporter_ratio": {}
        }
    
    context.analytics_results = analytics_results
    
    # Reconstruct safety signals
    if insight.get("category") == "Safety":
        context.safety_signals = [{
            "severity": insight.get("priority", {}).get("priority_level", "medium"),
            "pattern": insight.get("title", "")
        }]
    
    return context

def _describe_action(log_entry: Dict) -> str:
    """Describe what the agent did"""
    agent = log_entry.get("agent", "")
    if "QueryUnderstanding" in agent:
        return "Parsed user query and extracted intent, entities, and filters"
    elif "DataRetrieval" in agent:
        return f"Retrieved {log_entry.get('matches', 0)} relevant inquiries"
    elif "Analytics" in agent:
        return "Analyzed data for temporal, geographic, and demographic patterns"
    elif "SafetySignal" in agent:
        return f"Detected {log_entry.get('signals_detected', 0)} safety signals"
    elif "InsightSynthesis" in agent:
        return "Combined all findings into coherent insight"
    return "Processed data"

