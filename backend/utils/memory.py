"""
Memory and State Persistence for Multi-Agent System
Persists conversation state and agent memory
"""
from typing import Dict, Any, Optional, List
import json
import uuid
from datetime import datetime, timedelta
from cachetools import TTLCache
import structlog

logger = structlog.get_logger()


class ConversationMemory:
    """In-memory conversation state storage with TTL"""
    
    def __init__(self, maxsize: int = 1000, ttl: int = 3600):
        """
        Initialize conversation memory
        
        Args:
            maxsize: Maximum number of conversations to store
            ttl: Time to live in seconds (default: 1 hour)
        """
        self.cache = TTLCache(maxsize=maxsize, ttl=ttl)
        logger.info("Conversation memory initialized", maxsize=maxsize, ttl=ttl)
    
    def store(self, conversation_id: str, state: Dict[str, Any]):
        """Store conversation state"""
        self.cache[conversation_id] = {
            "state": state,
            "updated_at": datetime.now().isoformat(),
            "conversation_id": conversation_id
        }
        logger.debug("Conversation state stored", conversation_id=conversation_id)
    
    def retrieve(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve conversation state"""
        if conversation_id in self.cache:
            logger.debug("Conversation state retrieved", conversation_id=conversation_id)
            return self.cache[conversation_id]["state"]
        logger.debug("Conversation state not found", conversation_id=conversation_id)
        return None
    
    def exists(self, conversation_id: str) -> bool:
        """Check if conversation exists"""
        return conversation_id in self.cache
    
    def delete(self, conversation_id: str):
        """Delete conversation state"""
        if conversation_id in self.cache:
            del self.cache[conversation_id]
            logger.debug("Conversation state deleted", conversation_id=conversation_id)
    
    def list_conversations(self) -> List[str]:
        """List all conversation IDs"""
        return list(self.cache.keys())
    
    def clear_expired(self):
        """Clear expired conversations (handled automatically by TTLCache)"""
        # TTLCache handles expiration automatically
        pass


class AgentMemory:
    """Persistent memory for agents across conversations"""
    
    def __init__(self):
        self.memory_store: Dict[str, Dict[str, Any]] = {}
        logger.info("Agent memory initialized")
    
    def store_agent_knowledge(self, agent_name: str, key: str, value: Any):
        """Store knowledge for an agent"""
        if agent_name not in self.memory_store:
            self.memory_store[agent_name] = {}
        
        self.memory_store[agent_name][key] = {
            "value": value,
            "updated_at": datetime.now().isoformat()
        }
        logger.debug("Agent knowledge stored", agent=agent_name, key=key)
    
    def retrieve_agent_knowledge(self, agent_name: str, key: str) -> Optional[Any]:
        """Retrieve knowledge for an agent"""
        if agent_name in self.memory_store and key in self.memory_store[agent_name]:
            logger.debug("Agent knowledge retrieved", agent=agent_name, key=key)
            return self.memory_store[agent_name][key]["value"]
        return None
    
    def get_agent_memory(self, agent_name: str) -> Dict[str, Any]:
        """Get all memory for an agent"""
        return self.memory_store.get(agent_name, {})


class StatePersistence:
    """Persist and restore agent state"""
    
    def __init__(self, memory: Optional[ConversationMemory] = None):
        self.memory = memory or ConversationMemory()
        logger.info("State persistence initialized")
    
    def save_state(self, conversation_id: str, state: Dict[str, Any]):
        """Save agent state"""
        try:
            # Extract key state information
            state_snapshot = {
                "query": state.get("query", ""),
                "user_intent": state.get("user_intent", ""),
                "entities": state.get("entities", {}),
                "filters": state.get("filters", {}),
                "analysis_type": state.get("analysis_type", ""),
                "retrieved_data_count": len(state.get("retrieved_data", [])),
                "analytics_summary": self._summarize_analytics(state.get("analytics_results", {})),
                "safety_signals_count": len(state.get("safety_signals", [])),
                "execution_log": state.get("execution_log", []),
                "metadata": state.get("metadata", {}),
                "saved_at": datetime.now().isoformat()
            }
            
            self.memory.store(conversation_id, state_snapshot)
            logger.info("State saved", conversation_id=conversation_id)
        except Exception as e:
            logger.error("Failed to save state", conversation_id=conversation_id, error=str(e))
    
    def load_state(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """Load agent state"""
        try:
            state = self.memory.retrieve(conversation_id)
            if state:
                logger.info("State loaded", conversation_id=conversation_id)
            return state
        except Exception as e:
            logger.error("Failed to load state", conversation_id=conversation_id, error=str(e))
            return None
    
    def _summarize_analytics(self, analytics_results: Dict[str, Any]) -> Dict[str, Any]:
        """Create a summary of analytics results for storage"""
        summary = {}
        
        if "temporal" in analytics_results:
            temporal = analytics_results["temporal"]
            summary["temporal"] = {
                "trend": temporal.get("trend", "unknown"),
                "total_cases": temporal.get("total_cases", 0)
            }
        
        if "geographic" in analytics_results:
            geo = analytics_results["geographic"]
            summary["geographic"] = {
                "concentrations_count": len(geo.get("concentrations", {})),
                "top_countries": list(geo.get("concentrations", {}).keys())[:3]
            }
        
        if "symptoms" in analytics_results:
            symptoms = analytics_results["symptoms"]
            summary["symptoms"] = {
                "symptom_count": len(symptoms) if isinstance(symptoms, dict) else 0,
                "top_symptoms": list(symptoms.keys())[:5] if isinstance(symptoms, dict) else []
            }
        
        return summary


# Global instances
conversation_memory = ConversationMemory(maxsize=1000, ttl=3600)
agent_memory = AgentMemory()
state_persistence = StatePersistence(memory=conversation_memory)

