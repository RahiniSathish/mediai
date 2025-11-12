"""
Analytics Agent
Multi-dimensional pattern detection
"""
from typing import Dict, List
from collections import defaultdict, Counter
from datetime import datetime
from langchain_openai import ChatOpenAI
import structlog

from backend.core.config import config
from backend.models.schemas import AgentState

logger = structlog.get_logger()


class AnalyticsAgent:
    """Analytics Agent"""
    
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
        """Perform multi-dimensional analysis"""
        try:
            documents = state.get("retrieved_documents", [])
            intent = state.get("query_intent", {})
            
            if not documents:
                state["analytics_results"] = {"error": "No documents to analyze"}
                return state
            
            # Perform different types of analysis based on intent
            analysis_type = intent.get("analysis_type", "general")
            
            results = {}
            
            if analysis_type in ["trend_analysis", "time_series"]:
                results["temporal"] = await self._temporal_analysis(documents)
            
            if analysis_type in ["geographic", "regional"]:
                results["geographic"] = await self._geographic_analysis(documents)
            
            if analysis_type in ["comparative", "product_comparison"]:
                results["comparative"] = await self._comparative_analysis(documents)
            
            # Always perform frequency analysis
            results["frequency"] = self._frequency_analysis(documents)
            
            # Statistical significance
            results["statistical"] = self._statistical_analysis(documents)
            
            state["analytics_results"] = results
            state["messages"].append(f"Analytics: Completed {len(results)} analysis types")
            state["agent_outputs"]["analytics"] = results
            
            logger.info("Analytics completed", analysis_types=len(results))
            return state
            
        except Exception as e:
            logger.error("AnalyticsAgent error", error=str(e))
            state["error"] = f"AnalyticsAgent error: {str(e)}"
            state["messages"].append(f"Analytics: Error - {str(e)}")
            state["analytics_results"] = {}
            return state
    
    async def _temporal_analysis(self, documents: List[Dict]) -> Dict:
        """Analyze temporal trends"""
        time_series = defaultdict(int)
        
        for doc in documents:
            date = doc.get("case_created_on") or doc.get("date")
            if date:
                try:
                    if isinstance(date, str):
                        date_obj = datetime.fromisoformat(date.replace('Z', '+00:00'))
                    else:
                        date_obj = date
                    period = date_obj.strftime("%Y-%m")
                    time_series[period] += 1
                except:
                    pass
        
        # Calculate trend
        periods = sorted(time_series.keys())
        if len(periods) >= 2:
            first_count = time_series[periods[0]]
            last_count = time_series[periods[-1]]
            
            change = ((last_count - first_count) / first_count * 100) if first_count > 0 else 0
            trend = "increasing" if change > 10 else "decreasing" if change < -10 else "stable"
        else:
            change = 0
            trend = "insufficient_data"
        
        return {
            "time_series": dict(time_series),
            "trend": trend,
            "change_percentage": change,
            "period_count": len(periods)
        }
    
    async def _geographic_analysis(self, documents: List[Dict]) -> Dict:
        """Analyze geographic patterns"""
        countries = [doc.get("country") for doc in documents if doc.get("country")]
        country_counts = Counter(countries)
        
        total = len(documents)
        
        patterns = []
        for country, count in country_counts.most_common(5):
            percentage = (count / total * 100) if total > 0 else 0
            
            # Identify hotspots (>30% concentration)
            if percentage > 30:
                patterns.append(f"{country}: Hotspot - {percentage:.1f}% of inquiries")
        
        return {
            "distribution": dict(country_counts),
            "hotspots": patterns,
            "total_countries": len(country_counts)
        }
    
    async def _comparative_analysis(self, documents: List[Dict]) -> Dict:
        """Compare products or segments"""
        product_metrics = defaultdict(lambda: {"count": 0, "issues": []})
        
        for doc in documents:
            product = doc.get("trade_name") or doc.get("product", "Unknown")
            product_metrics[product]["count"] += 1
            
            if doc.get("issue_type") or doc.get("description"):
                issue = doc.get("issue_type") or doc.get("description", "")[:50]
                product_metrics[product]["issues"].append(issue)
        
        # Calculate comparative scores
        comparisons = {}
        for product, metrics in product_metrics.items():
            comparisons[product] = {
                "inquiry_count": metrics["count"],
                "unique_issues": len(set(metrics["issues"])),
                "top_issues": Counter(metrics["issues"]).most_common(3)
            }
        
        return {
            "products": comparisons,
            "total_products": len(comparisons)
        }
    
    def _frequency_analysis(self, documents: List[Dict]) -> Dict:
        """Analyze frequency of topics"""
        topics = []
        for doc in documents:
            if doc.get("topics"):
                if isinstance(doc["topics"], list):
                    topics.extend(doc["topics"])
                else:
                    topics.append(doc["topics"])
            elif doc.get("description"):
                # Extract keywords from description
                desc = doc["description"].lower()
                keywords = ["safety", "efficacy", "dosage", "side effect", "adverse"]
                for keyword in keywords:
                    if keyword in desc:
                        topics.append(keyword)
        
        topic_freq = Counter(topics)
        
        return {
            "top_topics": topic_freq.most_common(10),
            "total_unique_topics": len(topic_freq)
        }
    
    def _statistical_analysis(self, documents: List[Dict]) -> Dict:
        """Calculate statistical significance"""
        n = len(documents)
        
        # Minimum threshold for trend analysis
        MIN_INQUIRIES_FOR_TREND = 10
        
        if n < MIN_INQUIRIES_FOR_TREND:
            return {
                "significant": False,
                "reason": "Insufficient data for statistical analysis"
            }
        
        return {
            "significant": n >= MIN_INQUIRIES_FOR_TREND,
            "sample_size": n,
            "confidence_level": 0.95 if n >= 30 else 0.80
        }

