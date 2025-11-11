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
        
        Example workflow:
        1. QueryUnderstandingAgent → Parse intent
        2. DataRetrievalAgent → Fetch relevant data
        3. AnalyticsAgent → Analyze patterns
        4. SafetySignalAgent → Check safety (if safety-related)
        5. InsightSynthesisAgent → Combine into final insight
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
            
            # Step 2: Data Retrieval (always needed)
            result = await self.retrieval_agent.execute(context)
            execution_log.append({
                "step": 2,
                "agent": "DataRetrievalAgent",
                "status": "success" if result.success else "failed",
                "matches": len(context.retrieved_data) if hasattr(context, 'retrieved_data') else 0
            })
            
            # Continue even if no data - let other agents work with empty data
            # This allows testing the workflow even without embeddings
            if result.success:
                self._apply_result(context, result)
            else:
                # Still continue - other agents can work
                pass
            
            # Step 3: Analytics (always needed for insights)
            result = await self.analytics_agent.execute(context)
            execution_log.append({
                "step": 3,
                "agent": "AnalyticsAgent",
                "status": "success" if result.success else "failed"
            })
            self._apply_result(context, result)
            
            # Step 4: Safety Signal (only if safety-related query)
            # Dynamic routing based on query type
            if self._needs_safety_analysis(context):
                result = await self.safety_agent.execute(context)
                execution_log.append({
                    "step": 4,
                    "agent": "SafetySignalAgent",
                    "status": "success" if result.success else "failed",
                    "signals_detected": len(context.safety_signals)
                })
                self._apply_result(context, result)
            
            # Step 5: Insight Synthesis (always last)
            result = await self.synthesis_agent.execute(context)
            execution_log.append({
                "step": 5,
                "agent": "InsightSynthesisAgent",
                "status": "success" if result.success else "failed"
            })
            
            if not result.success:
                return self._error_response("Insight synthesis failed", execution_log)
            
            # Return final insight with execution log
            insight = result.output
            insight["execution_log"] = execution_log
            insight["reasoning_chain"] = self._build_reasoning_chain(execution_log, context)
            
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
    
    def _needs_safety_analysis(self, context: AgentContext) -> bool:
        """
        Dynamic routing - determine if safety analysis is needed
        """
        intent = context.user_intent or ""
        query_lower = context.query.lower()
        
        # Safety-related keywords
        safety_indicators = [
            "safety", "side effect", "adverse", "concern", "risk",
            "emerging", "new pattern", "signal"
        ]
        
        return (
            "safety" in intent.lower() or
            any(indicator in query_lower for indicator in safety_indicators) or
            context.analysis_type == "emerging_trends"
        )
    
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

