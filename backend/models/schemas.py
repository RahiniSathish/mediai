"""
Agent schemas and type definitions
"""
from typing import TypedDict, Annotated, List, Dict, Any, Optional
from enum import Enum
from dataclasses import dataclass, field
import operator
import uuid


class InsightCategory(str, Enum):
    """Insight categories"""
    SAFETY = "Safety"
    COMMERCIAL = "Commercial"
    OPERATIONAL = "Operational"


class UrgencyLevel(str, Enum):
    """Urgency levels"""
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class AgentState(TypedDict):
    """Shared state across all agents (used by LangGraph orchestrator)"""
    query: str
    inquiry_data: List[Dict[str, Any]]
    retrieved_documents: List[Dict[str, Any]]
    query_intent: Dict[str, Any]
    analytics_results: Dict[str, Any]
    safety_assessment: Optional[Dict[str, Any]]
    commercial_insights: Optional[Dict[str, Any]]
    synthesized_insight: Optional[Dict[str, Any]]
    confidence_score: float
    messages: Annotated[List[str], operator.add]
    agent_outputs: Dict[str, Any]
    error: Optional[str]
    conversation_id: str


@dataclass
class AgentContext:
    """
    Legacy agent context type
    Used for explanation services and backward compatibility
    
    Note: The actual multi-agent orchestration uses AgentState (above),
    not AgentContext. This is kept for explanation/legacy purposes only.
    """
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
    """
    Legacy agent result type
    Used for explanation services and backward compatibility
    """
    agent_name: str
    success: bool
    output: Dict[str, Any]
    context_updates: Dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.0
    error: Optional[str] = None

