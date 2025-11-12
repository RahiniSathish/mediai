"""
Insight Synthesis Agent
Consolidates multi-agent results into coherent insights
"""
from typing import Dict, List
from datetime import datetime
import uuid
from langchain_openai import ChatOpenAI
import structlog

from backend.core.config import config
from backend.models.schemas import AgentState, InsightCategory, UrgencyLevel

logger = structlog.get_logger()


class InsightSynthesisAgent:
    """Insight Synthesis Agent"""
    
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
    
    async def run(self, state: AgentState) -> AgentState:
        """Synthesize final insight from all agent outputs"""
        try:
            # Gather all agent outputs - ensure they're dicts, not None
            query_intent = state.get("query_intent") or {}
            analytics = state.get("analytics_results") or {}
            safety = state.get("safety_assessment") or {}
            documents = state.get("retrieved_documents", [])
            
            # Create synthesis
            synthesis = await self._synthesize_insight(
                query=state["query"],
                intent=query_intent,
                analytics=analytics,
                safety=safety,
                document_count=len(documents),
                documents=documents
            )
            
            state["synthesized_insight"] = synthesis
            state["confidence_score"] = synthesis["confidence_score"]
            state["messages"].append("InsightSynthesis: Final insight generated")
            state["agent_outputs"]["synthesis"] = synthesis
            
            logger.info("Insight synthesis completed", insight_id=synthesis.get("id"))
            return state
            
        except Exception as e:
            logger.error("InsightSynthesisAgent error", error=str(e))
            state["error"] = f"InsightSynthesisAgent error: {str(e)}"
            state["messages"].append(f"InsightSynthesis: Error - {str(e)}")
            state["synthesized_insight"] = None
            return state
    
    async def _synthesize_insight(
        self,
        query: str,
        intent: Dict,
        analytics: Dict,
        safety: Dict,
        document_count: int,
        documents: List[Dict] = None
    ) -> Dict:
        """Synthesize comprehensive insight"""
        
        # Ensure all inputs are dicts, not None
        intent = intent or {}
        analytics = analytics or {}
        safety = safety or {}
        documents = documents or []
        
        # Determine primary category
        category = self._determine_category(intent, safety)
        
        # Generate title
        title = self._generate_title(intent, analytics, safety)
        
        # Generate summary
        summary = self._generate_summary(query, analytics, safety, document_count)
        
        # Calculate confidence
        confidence = self._calculate_confidence(analytics, safety, document_count)
        
        # Determine urgency
        urgency = self._determine_urgency(safety, analytics, category)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(category, safety, analytics)
        
        return {
            "id": str(uuid.uuid4()),
            "title": title,
            "summary": summary,
            "category": category.value if isinstance(category, InsightCategory) else category,
            "confidence_score": confidence,
            "urgency": urgency.value if isinstance(urgency, UrgencyLevel) else urgency,
            "recommendations": recommendations,
            "evidence_count": document_count,
            "analytics_summary": self._summarize_analytics(analytics),
            "key_findings": self._extract_key_findings(analytics, safety),
            "created_at": datetime.now().isoformat(),
            "status": "pending_review",
            "query": query,
            "supporting_cases": documents[:10] if documents else []
        }
    
    def _determine_category(self, intent: Dict, safety: Dict) -> str:
        """Determine insight category"""
        if safety and safety.get("is_signal"):
            return InsightCategory.SAFETY.value
        
        intent_type = intent.get("intent", "").lower() if intent else ""
        if "commercial" in intent_type or "market" in intent_type:
            return InsightCategory.COMMERCIAL.value
        
        return InsightCategory.OPERATIONAL.value
    
    def _generate_title(self, intent: Dict, analytics: Dict, safety: Dict) -> str:
        """Generate concise insight title"""
        if safety and safety.get("is_signal"):
            signal_type = safety.get("signal_type", "safety concern")
            return f"Safety Signal: {signal_type.replace('_', ' ').title()}"
        
        entities = intent.get("entities", {}) if intent else {}
        products = entities.get("products", []) if entities else []
        if not products and entities.get("trade_name"):
            products = [entities["trade_name"]]
        
        temporal = analytics.get("temporal", {}) if analytics else {}
        trend = temporal.get("trend", "pattern") if temporal else "pattern"
        
        if products and products[0]:
            return f"{products[0]}: {trend.title()} Trend Detected"
        
        return f"Medical Inquiry {trend.title()} Analysis"
    
    def _generate_summary(
        self,
        query: str,
        analytics: Dict,
        safety: Dict,
        doc_count: int
    ) -> str:
        """Generate comprehensive summary"""
        parts = []
        
        # Opening statement
        parts.append(f"Analysis of {doc_count} medical inquiries reveals:")
        
        # Safety findings
        if safety and safety.get("is_signal"):
            parts.append(
                f"⚠️ Safety signal detected: {safety.get('total_reports', 0)} reports "
                f"with {safety.get('severity_distribution', {}).get('severe', 0)} severe cases."
            )
        
        # Temporal trends
        temporal = analytics.get("temporal", {}) if analytics else {}
        if temporal and temporal.get("trend") in ["increasing", "decreasing"]:
            change = temporal.get("change_percentage", 0)
            parts.append(
                f"📈 {temporal['trend'].title()} trend: {abs(change):.1f}% change over analyzed period."
            )
        
        # Geographic patterns
        geographic = analytics.get("geographic", {}) if analytics else {}
        if geographic and geographic.get("hotspots"):
            parts.append(f"🌍 Geographic concentration: {'; '.join(geographic['hotspots'][:2])}")
        
        # Key topics
        frequency = analytics.get("frequency", {}) if analytics else {}
        if frequency and frequency.get("top_topics"):
            top_topic = frequency["top_topics"][0]
            parts.append(f"🔍 Primary concern: {top_topic[0]} ({top_topic[1]} mentions)")
        
        if len(parts) == 1:  # Only opening statement
            parts.append("No significant patterns detected in the available data.")
        
        return " ".join(parts)
    
    def _calculate_confidence(self, analytics: Dict, safety: Dict, doc_count: int) -> float:
        """Calculate overall confidence score"""
        # Base confidence from sample size
        size_confidence = min(0.9, 0.5 + (doc_count / 100) * 0.4)
        
        # Statistical confidence
        stats = analytics.get("statistical", {}) if analytics else {}
        stat_confidence = 0.9 if stats.get("significant") else 0.6
        
        # Safety signal confidence
        safety_confidence = safety.get("confidence", 0.5) if (safety and safety.get("is_signal")) else size_confidence
        
        # Weighted average
        confidence = (
            size_confidence * 0.3 +
            stat_confidence * 0.3 +
            safety_confidence * 0.4
        )
        
        return round(confidence, 2)
    
    def _determine_urgency(self, safety: Dict, analytics: Dict, category: str) -> str:
        """Determine urgency level"""
        if safety and safety.get("requires_immediate_review"):
            return UrgencyLevel.CRITICAL.value
        
        if safety and safety.get("is_signal"):
            return UrgencyLevel.HIGH.value
        
        temporal = analytics.get("temporal", {}) if analytics else {}
        if temporal and temporal.get("change_percentage", 0) > 200:
            return UrgencyLevel.HIGH.value
        
        if category == InsightCategory.SAFETY.value:
            return UrgencyLevel.MEDIUM.value
        
        return UrgencyLevel.LOW.value
    
    def _generate_recommendations(self, category: str, safety: Dict, analytics: Dict) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []
        
        if safety and safety.get("is_signal"):
            recommendations.append(safety.get("recommendation", "Review safety data"))
        
        if category == InsightCategory.SAFETY.value:
            recommendations.append("Schedule medical affairs review")
            recommendations.append("Check regulatory reporting requirements")
        
        temporal = analytics.get("temporal", {}) if analytics else {}
        if temporal and temporal.get("trend") == "increasing":
            recommendations.append("Implement enhanced monitoring")
        
        geographic = analytics.get("geographic", {}) if analytics else {}
        if geographic and geographic.get("hotspots"):
            recommendations.append(f"Focus on geographic hotspots for targeted intervention")
        
        if not recommendations:
            recommendations.append("Continue monitoring for pattern evolution")
        
        return recommendations
    
    def _summarize_analytics(self, analytics: Dict) -> Dict:
        """Create summary of analytics results"""
        if not analytics:
            return {
                "temporal_trend": "unknown",
                "geographic_hotspots": 0,
                "statistical_significance": False
            }
        return {
            "temporal_trend": analytics.get("temporal", {}).get("trend", "unknown") if analytics.get("temporal") else "unknown",
            "geographic_hotspots": len(analytics.get("geographic", {}).get("hotspots", [])) if analytics.get("geographic") else 0,
            "statistical_significance": analytics.get("statistical", {}).get("significant", False) if analytics.get("statistical") else False
        }
    
    def _extract_key_findings(self, analytics: Dict, safety: Dict) -> List[str]:
        """Extract key findings"""
        findings = []
        
        # Safety findings
        if safety and safety.get("is_signal"):
            findings.append(f"Safety signal: {safety.get('signal_type', 'unknown')}")
        
        # Trend findings
        temporal = analytics.get("temporal", {}) if analytics else {}
        if temporal and temporal.get("trend") != "stable":
            findings.append(
                f"{temporal['trend'].title()} trend: "
                f"{abs(temporal.get('change_percentage', 0)):.1f}% change"
            )
        
        # Geographic findings
        geographic = analytics.get("geographic", {}) if analytics else {}
        if geographic and geographic.get("total_countries", 0) > 1:
            findings.append(f"Multi-country pattern: {geographic['total_countries']} countries")
        
        return findings

