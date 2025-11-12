"""
Legacy base agent class (not used by LangGraph agents)

Note: Current agents (QueryUnderstandingAgent, etc.) don't inherit from this.
They use LangGraph's AgentState and implement run() methods directly.
This class is kept for backward compatibility only.

AgentContext and AgentResult have been moved to backend.models.schemas
"""
from typing import Dict, Any
from backend.models.schemas import AgentContext, AgentResult

class BaseAgent:
    """
    Base class for agents (legacy - not used by LangGraph agents)
    
    Note: Current agents (QueryUnderstandingAgent, etc.) don't inherit from this.
    They use LangGraph's AgentState and implement run() methods directly.
    This class is kept for backward compatibility only.
    """
    def __init__(self, name: str):
        self.name = name
    
    async def execute(self, context: AgentContext) -> AgentResult:
        """Execute the agent's task"""
        raise NotImplementedError
    
    def validate_input(self, context: AgentContext) -> bool:
        """Validate that context has required inputs"""
        return True
    
    def update_context(self, context: AgentContext, updates: Dict[str, Any]):
        """Helper to update context"""
        for key, value in updates.items():
            if hasattr(context, key):
                setattr(context, key, value)
            else:
                context.metadata[key] = value

