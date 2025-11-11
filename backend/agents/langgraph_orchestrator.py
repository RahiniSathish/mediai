"""
Enhanced LangGraph-based Multi-Agent Orchestrator
Uses existing agent classes within LangGraph state machine
Agents can be used both standalone and within the orchestrator
"""
from typing import TypedDict, Annotated, Literal, Optional, AsyncIterator
try:
    from langgraph.graph import StateGraph, END
except ImportError:
    try:
        from langgraph.graph.state import StateGraph
        from langgraph.graph import END
    except ImportError:
        try:
            from langgraph import StateGraph, END
        except ImportError:
            raise ImportError(
                "LangGraph not installed. Install with: pip install langgraph langchain langchain-openai langchain-core"
            )

from backend.agents.base_agent import AgentContext, AgentResult
from backend.agents.query_understanding import QueryUnderstandingAgent
from backend.agents.data_retrieval import DataRetrievalAgent
from backend.agents.analytics import AnalyticsAgent
from backend.agents.safety_signal import SafetySignalAgent
from backend.agents.insight_synthesis import InsightSynthesisAgent
from backend.config import config
from backend.agents.tools import get_tools_for_agent
import json
import uuid
from datetime import datetime
from tenacity import retry, stop_after_attempt, wait_exponential
import structlog

# Configure structured logging
logger = structlog.get_logger()


class AgentState(TypedDict):
    """State shared across all agents in the graph"""
    query: str
    user_intent: str
    entities: dict
    filters: dict
    analysis_type: str
    retrieved_data: list
    analytics_results: dict
    safety_signals: list
    insight: dict
    execution_log: list
    conversation_id: str
    metadata: dict
    messages: list
    tool_calls: list


def _state_to_context(state: AgentState) -> AgentContext:
    """Convert LangGraph state to AgentContext"""
    return AgentContext(
        query=state.get("query", ""),
        user_intent=state.get("user_intent"),
        entities=state.get("entities", {}),
        filters=state.get("filters", {}),
        analysis_type=state.get("analysis_type"),
        retrieved_data=state.get("retrieved_data", []),
        analytics_results=state.get("analytics_results", {}),
        safety_signals=state.get("safety_signals", []),
        conversation_id=state.get("conversation_id", str(uuid.uuid4())),
        metadata=state.get("metadata", {})
    )


def _context_to_state_updates(context: AgentContext, result: AgentResult) -> dict:
    """Convert AgentResult to state updates"""
    updates = {}
    
    # Apply context updates from result
    for key, value in result.context_updates.items():
        updates[key] = value
    
    # Also update from context directly
    if context.user_intent:
        updates["user_intent"] = context.user_intent
    if context.entities:
        updates["entities"] = context.entities
    if context.filters:
        updates["filters"] = context.filters
    if context.analysis_type:
        updates["analysis_type"] = context.analysis_type
    if context.retrieved_data:
        updates["retrieved_data"] = context.retrieved_data
    if context.analytics_results:
        updates["analytics_results"] = context.analytics_results
    if context.safety_signals:
        updates["safety_signals"] = context.safety_signals
    
    return updates


class EnhancedLangGraphOrchestrator:
    """
    Enhanced LangGraph-based multi-agent orchestrator
    
    Uses existing agent classes (QueryUnderstandingAgent, DataRetrievalAgent, etc.)
    within LangGraph state machine, so agents can be used both:
    1. Standalone: Use agents directly
    2. Within LangGraph: Use orchestrator for full workflow
    """
    
    def __init__(self):
        # Initialize agent instances (can be used standalone too)
        self.query_agent = QueryUnderstandingAgent()
        self.retrieval_agent = DataRetrievalAgent()
        self.analytics_agent = AnalyticsAgent()
        self.safety_agent = SafetySignalAgent()
        self.synthesis_agent = InsightSynthesisAgent()
        
        # Build the graph
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph state machine using existing agent classes"""
        workflow = StateGraph(AgentState)
        
        # Add nodes (agents) - using wrapper methods that call agent classes
        workflow.add_node("query_understanding", self._query_understanding_node)
        workflow.add_node("data_retrieval", self._data_retrieval_node)
        workflow.add_node("analytics", self._analytics_node)
        workflow.add_node("safety_signal", self._safety_signal_node)
        workflow.add_node("insight_synthesis", self._insight_synthesis_node)
        
        # Define the flow
        workflow.set_entry_point("query_understanding")
        workflow.add_edge("query_understanding", "data_retrieval")
        workflow.add_edge("data_retrieval", "analytics")
        
        # Analytics conditionally routes to safety_signal or insight_synthesis
        workflow.add_conditional_edges(
            "analytics",
            self._should_check_safety,
            {
                "safety": "safety_signal",
                "synthesis": "insight_synthesis"
            }
        )
        
        workflow.add_edge("safety_signal", "insight_synthesis")
        workflow.add_edge("insight_synthesis", END)
        
        return workflow.compile()
    
    def _should_check_safety(self, state: AgentState) -> Literal["safety", "synthesis"]:
        """Conditional routing: determine if safety analysis is needed"""
        query_lower = state.get("query", "").lower()
        intent = state.get("user_intent", "").lower()
        
        safety_indicators = [
            "safety", "side effect", "adverse", "concern", "risk",
            "emerging", "new pattern", "signal", "worry"
        ]
        
        # Use LLM for intelligent decision (or simple rule-based)
        if any(indicator in query_lower for indicator in safety_indicators) or "safety" in intent:
            return "safety"
        return "synthesis"
    
    async def _query_understanding_node(self, state: AgentState) -> AgentState:
        """Wrapper node that calls QueryUnderstandingAgent"""
        try:
            # Convert state to context
            context = _state_to_context(state)
            
            # Execute agent
            result = await self.query_agent.execute(context)
            
            # Convert result back to state updates
            updates = _context_to_state_updates(context, result)
            
            # Update state
            state.update(updates)
            
            # Log execution
            state.setdefault("execution_log", []).append({
                "step": 1,
                "agent": "QueryUnderstandingAgent",
                "status": "success" if result.success else "failed",
                "output": result.output,
                "confidence": result.confidence
            })
            
            logger.info("Query understanding completed", 
                       intent=state.get("user_intent"),
                       success=result.success)
            
        except Exception as e:
            logger.error("Query understanding failed", error=str(e))
            state["user_intent"] = "general_search"
            state["entities"] = {}
            state["filters"] = {}
            state["analysis_type"] = "general"
            state.setdefault("execution_log", []).append({
                "step": 1,
                "agent": "QueryUnderstandingAgent",
                "status": "failed",
                "error": str(e)
            })
        
        return state
    
    async def _data_retrieval_node(self, state: AgentState) -> AgentState:
        """Wrapper node that calls DataRetrievalAgent"""
        try:
            context = _state_to_context(state)
            result = await self.retrieval_agent.execute(context)
            
            updates = _context_to_state_updates(context, result)
            state.update(updates)
            
            state.setdefault("execution_log", []).append({
                "step": 2,
                "agent": "DataRetrievalAgent",
                "status": "success" if result.success else "failed",
                "matches": len(state.get("retrieved_data", [])),
                "confidence": result.confidence
            })
            
            logger.info("Data retrieval completed", 
                       matches=len(state.get("retrieved_data", [])))
            
        except Exception as e:
            logger.error("Data retrieval failed", error=str(e))
            state["retrieved_data"] = []
            state.setdefault("execution_log", []).append({
                "step": 2,
                "agent": "DataRetrievalAgent",
                "status": "failed",
                "error": str(e)
            })
        
        return state
    
    async def _analytics_node(self, state: AgentState) -> AgentState:
        """Wrapper node that calls AnalyticsAgent"""
        try:
            context = _state_to_context(state)
            
            if not context.retrieved_data:
                state["analytics_results"] = {}
                state.setdefault("execution_log", []).append({
                    "step": 3,
                    "agent": "AnalyticsAgent",
                    "status": "failed",
                    "error": "No data to analyze"
                })
                return state
            
            result = await self.analytics_agent.execute(context)
            
            updates = _context_to_state_updates(context, result)
            state.update(updates)
            
            state.setdefault("execution_log", []).append({
                "step": 3,
                "agent": "AnalyticsAgent",
                "status": "success" if result.success else "failed",
                "confidence": result.confidence
            })
            
            logger.info("Analytics completed", 
                       patterns_detected=len(state.get("analytics_results", {})))
            
        except Exception as e:
            logger.error("Analytics failed", error=str(e))
            state["analytics_results"] = {}
            state.setdefault("execution_log", []).append({
                "step": 3,
                "agent": "AnalyticsAgent",
                "status": "failed",
                "error": str(e)
            })
        
        return state
    
    async def _safety_signal_node(self, state: AgentState) -> AgentState:
        """Wrapper node that calls SafetySignalAgent"""
        try:
            context = _state_to_context(state)
            result = await self.safety_agent.execute(context)
            
            updates = _context_to_state_updates(context, result)
            state.update(updates)
            
            state.setdefault("execution_log", []).append({
                "step": 4,
                "agent": "SafetySignalAgent",
                "status": "success" if result.success else "failed",
                "signals_detected": len(state.get("safety_signals", [])),
                "confidence": result.confidence
            })
            
            logger.info("Safety signal detection completed", 
                       signals_detected=len(state.get("safety_signals", [])))
            
        except Exception as e:
            logger.error("Safety signal detection failed", error=str(e))
            state["safety_signals"] = []
            state.setdefault("execution_log", []).append({
                "step": 4,
                "agent": "SafetySignalAgent",
                "status": "failed",
                "error": str(e)
            })
        
        return state
    
    async def _insight_synthesis_node(self, state: AgentState) -> AgentState:
        """Wrapper node that calls InsightSynthesisAgent"""
        try:
            context = _state_to_context(state)
            result = await self.synthesis_agent.execute(context)
            
            if result.success and result.output:
                insight = result.output
                
                # Ensure required fields
                if "id" not in insight:
                    insight["id"] = str(uuid.uuid4())
                if "created_at" not in insight:
                    insight["created_at"] = datetime.now().isoformat()
                if "status" not in insight:
                    insight["status"] = "pending_review"
                if "query" not in insight:
                    insight["query"] = state.get("query", "")
                if "execution_log" not in insight:
                    insight["execution_log"] = state.get("execution_log", [])
                
                state["insight"] = insight
                
                logger.info("Insight synthesis completed", 
                           insight_id=insight.get("id"),
                           confidence=insight.get("confidence_score", 0.0))
            else:
                # Fallback insight
                state["insight"] = {
                    "id": str(uuid.uuid4()),
                    "title": f"Analysis for: {state.get('query', '')}",
                    "category": "Operational",
                    "confidence_score": 0.5,
                    "summary": f"Analyzed {len(state.get('retrieved_data', []))} inquiries",
                    "key_findings": [],
                    "recommended_actions": [],
                    "created_at": datetime.now().isoformat(),
                    "status": "pending_review",
                    "query": state.get("query", ""),
                    "execution_log": state.get("execution_log", [])
                }
            
            state.setdefault("execution_log", []).append({
                "step": 5,
                "agent": "InsightSynthesisAgent",
                "status": "success" if result.success else "failed",
                "confidence": result.confidence
            })
            
        except Exception as e:
            logger.error("Insight synthesis failed", error=str(e))
            state["insight"] = {
                "id": str(uuid.uuid4()),
                "title": f"Analysis for: {state.get('query', '')}",
                "category": "Operational",
                "confidence_score": 0.5,
                "summary": f"Error during synthesis: {str(e)}",
                "key_findings": [],
                "recommended_actions": [],
                "created_at": datetime.now().isoformat(),
                "status": "pending_review",
                "query": state.get("query", ""),
                "execution_log": state.get("execution_log", [])
            }
            
            state.setdefault("execution_log", []).append({
                "step": 5,
                "agent": "InsightSynthesisAgent",
                "status": "failed",
                "error": str(e)
            })
        
        return state
    
    async def process_query(self, query: str) -> dict:
        """Main entry point: Process a user query through LangGraph workflow"""
        conversation_id = str(uuid.uuid4())
        
        logger.info("Processing query", 
                   query=query[:100], 
                   conversation_id=conversation_id)
        
        initial_state: AgentState = {
            "query": query,
            "user_intent": "",
            "entities": {},
            "filters": {},
            "analysis_type": "",
            "retrieved_data": [],
            "analytics_results": {},
            "safety_signals": [],
            "insight": {},
            "execution_log": [],
            "conversation_id": conversation_id,
            "metadata": {},
            "messages": [],
            "tool_calls": []
        }
        
        try:
            final_state = await self.graph.ainvoke(initial_state)
            
            insight = final_state.get("insight", {})
            if not insight:
                logger.warning("No insight generated", conversation_id=conversation_id)
                return {
                    "error": "Failed to generate insight",
                    "execution_log": final_state.get("execution_log", []),
                    "status": "failed"
                }
            
            logger.info("Query processing completed", 
                       conversation_id=conversation_id,
                       insight_id=insight.get("id"))
            
            return insight
            
        except Exception as e:
            logger.error("Query processing failed", 
                        error=str(e), 
                        conversation_id=conversation_id)
            return {
                "error": str(e),
                "execution_log": initial_state.get("execution_log", []),
                "status": "failed"
            }
    
    async def stream_query(self, query: str) -> AsyncIterator[dict]:
        """Stream query processing for real-time updates"""
        conversation_id = str(uuid.uuid4())
        
        initial_state: AgentState = {
            "query": query,
            "user_intent": "",
            "entities": {},
            "filters": {},
            "analysis_type": "",
            "retrieved_data": [],
            "analytics_results": {},
            "safety_signals": [],
            "insight": {},
            "execution_log": [],
            "conversation_id": conversation_id,
            "metadata": {},
            "messages": [],
            "tool_calls": []
        }
        
        async for event in self.graph.astream(initial_state):
            yield {
                "type": "state_update",
                "conversation_id": conversation_id,
                "event": event
            }
            
            # Check if we have a final insight
            for node_name, node_state in event.items():
                if "insight" in node_state and node_state["insight"]:
                    yield {
                        "type": "insight",
                        "conversation_id": conversation_id,
                        "insight": node_state["insight"]
                    }


# Alias for backward compatibility
LangGraphOrchestrator = EnhancedLangGraphOrchestrator
