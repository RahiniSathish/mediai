"""
Multi-Agent Orchestrator
Coordinates agent workflow, manages shared context, and routes dynamically
"""
from backend.agents.base_agent import AgentContext, AgentResult
from backend.agents.query_understanding import QueryUnderstandingAgent
from backend.agents.data_retrieval import DataRetrievalAgent
from backend.agents.analytics import AnalyticsAgent
from backend.agents.safety_signal import SafetySignalAgent
from backend.agents.insight_synthesis import InsightSynthesisAgent
from typing import List, Dict

class AgentOrchestrator:
    """
    Coordinates multiple agents working together
    - Coordinated workflow execution
    - Agent-to-agent communication with shared context
    - Dynamic routing based on query type
    """
    
    def __init__(self):
        # Initialize all agents
        self.query_agent = QueryUnderstandingAgent()
        self.retrieval_agent = DataRetrievalAgent()
        self.analytics_agent = AnalyticsAgent()
        self.safety_agent = SafetySignalAgent()
        self.synthesis_agent = InsightSynthesisAgent()
        
        # Agent registry
        self.agents = {
            "query_understanding": self.query_agent,
            "data_retrieval": self.retrieval_agent,
            "analytics": self.analytics_agent,
            "safety_signal": self.safety_agent,
            "insight_synthesis": self.synthesis_agent
        }
    
    async def process_query(self, query: str) -> Dict:
        """
        Main entry point: Process a user query through multi-agent workflow
        Uses FR-009 dynamic routing to determine which agents to execute
        
        Example workflows:
        - Safety query: QueryUnderstanding → DataRetrieval → Analytics → SafetySignal → InsightSynthesis
        - Commercial query: QueryUnderstanding → DataRetrieval → Analytics → InsightSynthesis
        - Simple query: QueryUnderstanding → DataRetrieval
        """
        # Initialize shared context
        context = AgentContext(query=query)
        execution_log = []
        
        try:
            # Step 1: Query Understanding (always first)
            result = await self.query_agent.execute(context)
            execution_log.append({
                "step": 1,
                "agent": "QueryUnderstandingAgent",
                "status": "success" if result.success else "failed",
                "output": result.output
            })
            
            if not result.success:
                return self._error_response("Query understanding failed", execution_log)
            
            # Update context with query understanding results
            self._apply_result(context, result)
            
            # FR-009: Determine dynamic route based on query type
            agent_route = self._determine_agent_route(context)
            execution_log.append({
                "step": "routing",
                "agent": "DynamicRouter",
                "route": agent_route,
                "query_type": context.metadata.get("query_type", "unknown")
            })
            
            step_number = 2
            
            # Execute agents based on dynamic route
            for agent_name in agent_route[1:]:  # Skip query_understanding (already done)
                if agent_name == "data_retrieval":
                    result = await self.retrieval_agent.execute(context)
                    execution_log.append({
                        "step": step_number,
                        "agent": "DataRetrievalAgent",
                        "status": "success" if result.success else "failed",
                        "matches": len(context.retrieved_data) if hasattr(context, 'retrieved_data') else 0
                    })
                    if result.success:
                        self._apply_result(context, result)
                
                elif agent_name == "analytics":
                    result = await self.analytics_agent.execute(context)
                    execution_log.append({
                        "step": step_number,
                        "agent": "AnalyticsAgent",
                        "status": "success" if result.success else "failed"
                    })
                    self._apply_result(context, result)
                
                elif agent_name == "safety_signal":
                    result = await self.safety_agent.execute(context)
                    execution_log.append({
                        "step": step_number,
                        "agent": "SafetySignalAgent",
                        "status": "success" if result.success else "failed",
                        "signals_detected": len(context.safety_signals)
                    })
                    self._apply_result(context, result)
                
                elif agent_name == "insight_synthesis":
                    result = await self.synthesis_agent.execute(context)
                    execution_log.append({
                        "step": step_number,
                        "agent": "InsightSynthesisAgent",
                        "status": "success" if result.success else "failed"
                    })
                    if not result.success:
                        return self._error_response("Insight synthesis failed", execution_log)
                
                step_number += 1
            
            # Return final insight with execution log
            if "insight_synthesis" in agent_route:
                insight = result.output
            else:
                # For simple queries without synthesis, return data retrieval results
                insight = {
                    "query": query,
                    "results": context.retrieved_data[:20] if hasattr(context, 'retrieved_data') else [],
                    "total_matches": len(context.retrieved_data) if hasattr(context, 'retrieved_data') else 0,
                    "query_type": context.metadata.get("query_type", "simple_data_retrieval")
                }
            
            insight["execution_log"] = execution_log
            insight["reasoning_chain"] = self._build_reasoning_chain(execution_log, context)
            insight["routing_info"] = {
                "query_type": context.metadata.get("query_type", "unknown"),
                "agents_executed": agent_route,
                "agents_skipped": [a for a in self.agents.keys() if a not in agent_route]
            }
            
            return insight
            
        except Exception as e:
            return {
                "error": str(e),
                "execution_log": execution_log,
                "status": "failed"
            }
    
    def _apply_result(self, context: AgentContext, result: AgentResult):
        """Apply agent result to shared context (Agent-to-agent communication)"""
        for key, value in result.context_updates.items():
            if hasattr(context, key):
                setattr(context, key, value)
            else:
                context.metadata[key] = value
        
        # Ensure filters are set directly on context if they exist in output
        if result.output and isinstance(result.output, dict):
            if 'filters' in result.output and result.output['filters']:
                context.filters = result.output['filters']
            if 'entities' in result.output and result.output['entities']:
                context.entities = result.output['entities']
    
    def _determine_agent_route(self, context: AgentContext) -> List[str]:
        """
        FR-009: Dynamic Agent Routing Based on Query Type
        Automatically determines which agents are needed based on query type
        
        Returns list of agent names to execute in order
        """
        query_lower = context.query.lower()
        intent = (context.user_intent or "").lower()
        analysis_type = context.analysis_type or ""
        
        # Always start with query understanding
        route = ["query_understanding"]
        
        # Always need data retrieval
        route.append("data_retrieval")
        
        # Determine query type
        query_type = self._classify_query_type(context, query_lower, intent, analysis_type)
        context.metadata["query_type"] = query_type
        
        # Route based on query type
        if query_type == "simple_data_retrieval":
            # Simple queries: just get data, no analysis needed
            # Skip analytics, safety, synthesis
            pass  # Only query_understanding and data_retrieval
        
        elif query_type == "safety_analysis":
            # Safety queries: full pipeline including safety signal detection
            route.append("analytics")
            route.append("safety_signal")
            route.append("insight_synthesis")
        
        elif query_type == "commercial_analysis":
            # Commercial queries: analytics but no safety analysis
            route.append("analytics")
            # Skip safety_signal
            route.append("insight_synthesis")
        
        elif query_type == "comparison":
            # Comparison queries: analytics and synthesis
            route.append("analytics")
            route.append("insight_synthesis")
        
        elif query_type == "trend_analysis":
            # Trend analysis: analytics and synthesis
            route.append("analytics")
            route.append("insight_synthesis")
        
        else:
            # Default: full pipeline except safety
            route.append("analytics")
            route.append("insight_synthesis")
        
        return route
    
    def _classify_query_type(self, context: AgentContext, query_lower: str, intent: str, analysis_type: str) -> str:
        """
        Classify query into types for dynamic routing
        """
        # Safety-related indicators
        safety_keywords = [
            "safety", "side effect", "adverse", "adverse event", "concern", "risk",
            "emerging", "new pattern", "signal", "warning", "dangerous",
            "harmful", "toxic", "contraindication"
        ]
        
        # Commercial/complaint indicators
        commercial_keywords = [
            "packaging", "complaint", "commercial", "customer service",
            "delivery", "shipping", "quality", "defect", "broken"
        ]
        
        # Comparison indicators
        comparison_keywords = [
            "compare", "comparison", "versus", "vs", "vs.", "difference",
            "better", "worse", "prefer"
        ]
        
        # Trend analysis indicators
        trend_keywords = [
            "trend", "increase", "decrease", "change", "over time",
            "pattern", "frequency", "rate"
        ]
        
        # Simple data retrieval indicators
        simple_keywords = [
            "show", "list", "all", "get", "fetch", "retrieve", "find",
            "search", "filter"
        ]
        
        # Check for safety queries
        if any(keyword in query_lower for keyword in safety_keywords):
            return "safety_analysis"
        if "safety" in intent or analysis_type == "emerging_trends":
            return "safety_analysis"
        
        # Check for commercial queries
        if any(keyword in query_lower for keyword in commercial_keywords):
            return "commercial_analysis"
        
        # Check for comparison queries
        if any(keyword in query_lower for keyword in comparison_keywords):
            return "comparison"
        
        # Check for trend analysis
        if any(keyword in query_lower for keyword in trend_keywords):
            return "trend_analysis"
        
        # Check for simple data retrieval (only if no analysis keywords)
        if any(keyword in query_lower for keyword in simple_keywords):
            # Only simple if no analysis keywords present
            analysis_keywords = safety_keywords + commercial_keywords + comparison_keywords + trend_keywords
            if not any(keyword in query_lower for keyword in analysis_keywords):
                return "simple_data_retrieval"
        
        # Default: general analysis
        return "general_analysis"
    
    def _build_reasoning_chain(self, execution_log: List, context: AgentContext) -> List:
        """Build explainable reasoning chain"""
        chain = []
        for log_entry in execution_log:
            chain.append({
                "step": log_entry.get("step"),
                "agent": log_entry.get("agent"),
                "action": self._describe_action(log_entry),
                "output": log_entry.get("output", {})
            })
        return chain
    
    def _describe_action(self, log_entry: Dict) -> str:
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
    
    def _error_response(self, error_msg: str, execution_log: List) -> Dict:
        """Generate error response"""
        return {
            "error": error_msg,
            "execution_log": execution_log,
            "status": "failed"
        }

