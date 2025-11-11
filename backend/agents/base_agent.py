"""
Multi-Agent Orchestration System
Implements coordinated workflow with shared context and dynamic routing
"""
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
import uuid

@dataclass
class AgentContext:
    """Shared context that agents pass to each other"""
    query: str
    user_intent: Optional[str] = None
    entities: Dict[str, Any] = field(default_factory=dict)
    filters: Dict[str, Any] = field(default_factory=dict)
    analysis_type: Optional[str] = None
    retrieved_data: List[Dict] = field(default_factory=list)
    analytics_results: Dict[str, Any] = field(default_factory=dict)
    safety_signals: List[Dict] = field(default_factory=list)
    previous_results: List[Dict] = field(default_factory=list)
    conversation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class AgentResult:
    """Result from an agent execution"""
    agent_name: str
    success: bool
    output: Dict[str, Any]
    context_updates: Dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.0
    error: Optional[str] = None

class BaseAgent:
    """Base class for all agents"""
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

