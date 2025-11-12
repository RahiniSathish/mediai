"""
Safety Signal Agent
Medical safety concern detection
"""
from typing import Dict, List
from langchain_openai import ChatOpenAI
import structlog

from backend.core.config import config
from backend.models.schemas import AgentState

logger = structlog.get_logger()


class SafetySignalAgent:
    """Safety Signal Agent"""
    
    def __init__(self):
        # Prefer OpenAI if both are configured
        if config.use_openai:
            self.llm = ChatOpenAI(
                model="gpt-4-turbo-preview",
                api_key=config.OPENAI_API_KEY,
                temperature=0.3
            )
        elif config.use_azure_openai:
            self.llm = ChatOpenAI(
                model=config.AZURE_OPENAI_DEPLOYMENT_NAME,
                api_key=config.AZURE_OPENAI_API_KEY,
                temperature=0.3,
                model_kwargs={
                    "azure_endpoint": config.AZURE_OPENAI_ENDPOINT,
                    "api_version": config.AZURE_OPENAI_API_VERSION
                }
            )
        else:
            raise ValueError("No LLM configuration found.")
        
        self.safety_keywords = [
            "side effect", "adverse", "reaction", "hospitalization",
            "emergency", "severe", "serious", "fatal", "death",
            "dizziness", "nausea", "falls", "injury", "allergy"
        ]
    
    async def run(self, state: AgentState) -> AgentState:
        """Detect and assess safety signals"""
        try:
            documents = state.get("retrieved_documents", [])
            analytics = state.get("analytics_results", {})
            
            if not documents:
                return state
            
            # Filter for safety-related documents
            safety_docs = self._filter_safety_documents(documents)
            
            if not safety_docs:
                state["messages"].append("SafetySignal: No safety concerns detected")
                return state
            
            # Assess severity and novelty
            assessment = await self._assess_safety_signal(safety_docs, analytics)
            
            state["safety_assessment"] = assessment
            
            if assessment["is_signal"]:
                state["messages"].append(
                    f"SafetySignal: ALERT - {assessment['signal_type']} detected "
                    f"(confidence: {assessment['confidence']:.2f})"
                )
            else:
                state["messages"].append("SafetySignal: No significant safety signals")
            
            state["agent_outputs"]["safety_signal"] = assessment
            
            logger.info("Safety signal check completed", is_signal=assessment.get("is_signal", False))
            return state
            
        except Exception as e:
            logger.error("SafetySignalAgent error", error=str(e))
            state["error"] = f"SafetySignalAgent error: {str(e)}"
            state["messages"].append(f"SafetySignal: Error - {str(e)}")
            state["safety_assessment"] = None
            return state
    
    def _filter_safety_documents(self, documents: List[Dict]) -> List[Dict]:
        """Filter documents with safety keywords"""
        safety_docs = []
        
        for doc in documents:
            text = (doc.get("description") or doc.get("text") or str(doc)).lower()
            if any(keyword in text for keyword in self.safety_keywords):
                safety_docs.append(doc)
        
        return safety_docs
    
    async def _assess_safety_signal(self, documents: List[Dict], analytics: Dict) -> Dict:
        """Assess if pattern represents genuine safety signal"""
        
        # Count by severity
        severity_counts = {
            "severe": 0,
            "moderate": 0,
            "mild": 0
        }
        
        for doc in documents:
            text = (doc.get("description") or doc.get("text") or str(doc)).lower()
            if any(word in text for word in ["severe", "serious", "hospitalization", "fatal", "death"]):
                severity_counts["severe"] += 1
            elif any(word in text for word in ["moderate", "significant"]):
                severity_counts["moderate"] += 1
            else:
                severity_counts["mild"] += 1
        
        total = len(documents)
        severe_ratio = severity_counts["severe"] / total if total > 0 else 0
        
        # Check for temporal trend
        temporal = analytics.get("temporal", {})
        is_increasing = temporal.get("trend") == "increasing"
        
        # Determine if this is a signal
        is_signal = (
            total >= 5 and  # Minimum threshold
            (severe_ratio > 0.2 or  # >20% severe cases
             (is_increasing and temporal.get("change_percentage", 0) > 100))  # >100% increase
        )
        
        # Calculate confidence
        confidence = min(0.9, 0.5 + (total / 50) * 0.3 + severe_ratio * 0.2)
        
        return {
            "is_signal": is_signal,
            "signal_type": "adverse_event" if severe_ratio > 0.2 else "emerging_pattern",
            "confidence": confidence,
            "total_reports": total,
            "severity_distribution": severity_counts,
            "requires_immediate_review": severe_ratio > 0.3 or total > 20,
            "trend": temporal.get("trend", "unknown"),
            "recommendation": self._generate_recommendation(is_signal, severity_counts, total)
        }
    
    def _generate_recommendation(self, is_signal: bool, severity: Dict, total: int) -> str:
        """Generate actionable recommendation"""
        if not is_signal:
            return "Continue monitoring"
        
        if severity["severe"] > 5:
            return "URGENT: Immediate medical review required. Consider regulatory reporting."
        
        if total > 15:
            return "Schedule safety committee review within 48 hours"
        
        return "Enhanced monitoring recommended"

