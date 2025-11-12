"""
Query Understanding Agent
Converts natural language to analytical intent
"""
import json
import re
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
import structlog

from backend.core.config import config
from backend.models.schemas import AgentState

logger = structlog.get_logger()


class QueryUnderstandingAgent:
    """Query Understanding Agent"""
    
    def __init__(self):
        # Prefer OpenAI if both are configured
        if config.use_openai:
            self.llm = ChatOpenAI(
                model="gpt-4-turbo-preview",
                api_key=config.OPENAI_API_KEY,
                temperature=0.3,
                model_kwargs={"response_format": {"type": "json_object"}}
            )
        elif config.use_azure_openai:
            import os
            os.environ["AZURE_OPENAI_ENDPOINT"] = config.AZURE_OPENAI_ENDPOINT
            os.environ["AZURE_OPENAI_API_KEY"] = config.AZURE_OPENAI_API_KEY
            os.environ["AZURE_OPENAI_API_VERSION"] = config.AZURE_OPENAI_API_VERSION
            
            self.llm = ChatOpenAI(
                model=config.AZURE_OPENAI_DEPLOYMENT_NAME,
                azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
                api_key=config.AZURE_OPENAI_API_KEY,
                api_version=config.AZURE_OPENAI_API_VERSION,
                temperature=0.3,
            )
        else:
            raise ValueError("No LLM configuration found. Please configure OpenAI or Azure OpenAI.")
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a medical inquiry analyst. Your role is to understand user queries and extract:
            1. Primary intent (trend_analysis, safety_monitoring, product_comparison, etc.)
            2. Key entities (products, countries, timeframes, demographics)
            3. Analysis type required
            4. Filters to apply
            
            Return structured JSON with:
            - intent: string
            - entities: dict with products, geographies, timeframe, etc.
            - analysis_type: string
            - filters: dict
            - confidence: float (0-1)
            """),
            ("human", "Query: {query}\n\nContext: {context}")
        ])
    
    async def run(self, state: AgentState) -> AgentState:
        """Process query and extract intent"""
        try:
            query = state["query"]
            context = self._build_context(state)
            
            chain = self.prompt | self.llm
            response = await chain.ainvoke({
                "query": query,
                "context": context
            })
            
            # Parse response
            intent = self._parse_intent(response.content)
            
            state["query_intent"] = intent
            state["confidence_score"] = intent.get("confidence", 0.5)
            state["messages"].append(f"QueryUnderstanding: Identified intent as {intent['intent']}")
            state["agent_outputs"]["query_understanding"] = intent
            
            logger.info("Query understanding completed", intent=intent.get("intent"))
            return state
            
        except Exception as e:
            logger.error("QueryUnderstandingAgent error", error=str(e))
            state["error"] = f"QueryUnderstandingAgent error: {str(e)}"
            state["messages"].append(f"QueryUnderstanding: Error - {str(e)}")
            return state
    
    def _build_context(self, state: AgentState) -> str:
        """Build context from available data"""
        context_parts = []
        
        if state.get("inquiry_data"):
            context_parts.append(f"Available inquiries: {len(state['inquiry_data'])}")
        
        return "\n".join(context_parts) if context_parts else "No additional context"
    
    def _parse_intent(self, response: str) -> Dict[str, Any]:
        """Parse LLM response to structured intent"""
        try:
            # Try to parse as JSON
            if isinstance(response, str):
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group())
            else:
                return json.loads(response)
        except:
            pass
        
        # Fallback to basic intent
        return {
            "intent": "general_analysis",
            "entities": {},
            "analysis_type": "exploratory",
            "filters": {},
            "confidence": 0.6
        }

