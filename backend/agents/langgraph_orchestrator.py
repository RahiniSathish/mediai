"""
LangGraph-based Multi-Agent Orchestrator

Multi-Agent AI Processing System

Uses LangGraph for coordinated multi-agent workflow
"""
from typing import List, Dict, Any
import uuid
import asyncio
import structlog

try:
    from langgraph.graph import StateGraph, END  # type: ignore
except ImportError:
    # Fallback for different LangGraph versions
    try:
        from langgraph.graph.state import StateGraph  # type: ignore
        from langgraph.graph import END  # type: ignore
    except ImportError:
        raise ImportError(
            "LangGraph not installed. Install with: pip install langgraph langchain langchain-openai langchain-core"
        )

from backend.models.schemas import AgentState
from backend.agents.query_understanding_agent import QueryUnderstandingAgent
from backend.agents.data_retrieval_agent import DataRetrievalAgent
from backend.agents.analytics_agent import AnalyticsAgent
from backend.agents.safety_signal_agent import SafetySignalAgent
from backend.agents.insight_synthesis_agent import InsightSynthesisAgent

logger = structlog.get_logger()


class MedicalInsightsOrchestrator:
    """
    Main orchestrator using LangGraph
    Implements coordinated multi-agent workflow
    """
    
    def __init__(self, vector_store=None):
        self.vector_store = vector_store
        
        # Initialize agents
        self.query_agent = QueryUnderstandingAgent()
        self.retrieval_agent = DataRetrievalAgent(vector_store)
        self.analytics_agent = AnalyticsAgent()
        self.safety_agent = SafetySignalAgent()
        self.synthesis_agent = InsightSynthesisAgent()
        
        # Build graph
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build LangGraph workflow"""
        
        # Create state graph
        workflow = StateGraph(AgentState)
        
        # Add nodes for each agent
        workflow.add_node("query_understanding", self.query_agent.run)
        workflow.add_node("data_retrieval", self.retrieval_agent.run)
        workflow.add_node("analytics", self.analytics_agent.run)
        workflow.add_node("safety_check", self.safety_agent.run)
        workflow.add_node("synthesis", self.synthesis_agent.run)
        
        # Define workflow edges
        workflow.set_entry_point("query_understanding")
        
        workflow.add_edge("query_understanding", "data_retrieval")
        workflow.add_edge("data_retrieval", "analytics")
        workflow.add_edge("analytics", "safety_check")
        workflow.add_edge("safety_check", "synthesis")
        workflow.add_edge("synthesis", END)
        
        return workflow.compile()
    
    async def process_query(self, query: str, inquiry_data: List[Dict] = None) -> Dict[str, Any]:
        """
        Process user query through multi-agent workflow
        
        Args:
            query: Natural language query
            inquiry_data: Optional pre-loaded inquiry data
        
        Returns:
            Synthesized insight with full agent outputs
        """
        
        conversation_id = str(uuid.uuid4())
        
        # Initialize state
        initial_state: AgentState = {
            "query": query,
            "inquiry_data": inquiry_data or [],
            "retrieved_documents": [],
            "query_intent": {},
            "analytics_results": {},
            "safety_assessment": None,
            "commercial_insights": None,
            "synthesized_insight": None,
            "confidence_score": 0.0,
            "messages": [],
            "agent_outputs": {},
            "error": None,
            "conversation_id": conversation_id
        }
        
        # Run workflow
        try:
            final_state = await self.graph.ainvoke(initial_state)
            
            insight = final_state.get("synthesized_insight", {})
            
            if not insight:
                logger.warning("No insight generated", conversation_id=conversation_id)
                return {
                    "success": False,
                    "insight": None,
                    "confidence": 0.0,
                    "agent_outputs": final_state.get("agent_outputs", {}),
                    "messages": final_state.get("messages", []),
                    "error": final_state.get("error", "Failed to generate insight")
                }
            
            logger.info("Query processing completed", 
                       conversation_id=conversation_id,
                       insight_id=insight.get("id"))
            
            return {
                "success": final_state.get("error") is None,
                "insight": insight,
                "confidence": final_state.get("confidence_score", 0.0),
                "agent_outputs": final_state.get("agent_outputs", {}),
                "messages": final_state.get("messages", []),
                "error": final_state.get("error")
            }
            
        except Exception as e:
            logger.error("Query processing failed", error=str(e), conversation_id=conversation_id)
            return {
                "success": False,
                "insight": None,
                "confidence": 0.0,
                "agent_outputs": {},
                "messages": [],
                "error": str(e)
            }
    
    async def process_batch(self, queries: List[str]) -> List[Dict[str, Any]]:
        """Process multiple queries in parallel"""
        tasks = [self.process_query(query) for query in queries]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        return results


# ========== Factory Function & Aliases ==========

def create_orchestrator(vector_store=None) -> MedicalInsightsOrchestrator:
    """Create and return configured orchestrator"""
    return MedicalInsightsOrchestrator(vector_store=vector_store)


# Backward compatibility aliases
LangGraphOrchestrator = MedicalInsightsOrchestrator
EnhancedLangGraphOrchestrator = MedicalInsightsOrchestrator
