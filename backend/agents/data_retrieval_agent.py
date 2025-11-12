"""
Data Retrieval Agent
RAG-powered contextual data fetching
"""
from typing import Dict, List
from datetime import datetime
from langchain_openai import ChatOpenAI
import structlog

from backend.core.config import config
from backend.models.schemas import AgentState

logger = structlog.get_logger()


class DataRetrievalAgent:
    """Data Retrieval Agent"""
    
    def __init__(self, vector_store=None):
        self.vector_store = vector_store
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
        """Retrieve relevant documents using RAG"""
        try:
            intent = state.get("query_intent", {})
            query = state["query"]
            
            # Build semantic search query
            search_query = self._build_search_query(query, intent)
            
            # Retrieve from vector store
            documents = await self._semantic_search(search_query, intent.get("filters", {}))
            
            # Apply metadata filters
            filtered_docs = self._apply_filters(documents, intent)
            
            state["retrieved_documents"] = filtered_docs
            state["messages"].append(f"DataRetrieval: Retrieved {len(filtered_docs)} relevant documents")
            state["agent_outputs"]["data_retrieval"] = {
                "document_count": len(filtered_docs),
                "search_query": search_query
            }
            
            logger.info("Data retrieval completed", document_count=len(filtered_docs))
            return state
            
        except Exception as e:
            logger.error("DataRetrievalAgent error", error=str(e))
            state["error"] = f"DataRetrievalAgent error: {str(e)}"
            state["messages"].append(f"DataRetrieval: Error - {str(e)}")
            state["retrieved_documents"] = []
            return state
    
    def _build_search_query(self, query: str, intent: Dict) -> str:
        """Build optimized search query"""
        entities = intent.get("entities", {})
        query_parts = [query]
        
        if entities.get("products"):
            query_parts.extend(entities["products"])
        
        if entities.get("concepts"):
            query_parts.extend(entities["concepts"])
        
        return " ".join(query_parts)
    
    async def _semantic_search(self, query: str, filters: Dict) -> List[Dict]:
        """Perform semantic search in vector store"""
        results = []
        
        # Use actual vector store if available
        if self.vector_store:
            try:
                from backend.rag.search import semantic_search
                results = await semantic_search(query, filters=filters, top_k=50)
            except Exception as e:
                logger.warning("Vector store search failed", error=str(e))
        
        return results
    
    def _apply_filters(self, documents: List[Dict], intent: Dict) -> List[Dict]:
        """Apply metadata filters"""
        filters = intent.get("filters", {})
        
        if not filters:
            return documents
        
        filtered = documents
        
        # Apply date range filter
        if "date_range" in filters:
            filtered = [d for d in filtered if self._in_date_range(d, filters["date_range"])]
        
        # Apply product filter
        if "products" in filters or "trade_name" in filters:
            product_filter = filters.get("products") or filters.get("trade_name")
            if isinstance(product_filter, str):
                product_filter = [product_filter]
            filtered = [d for d in filtered if d.get("trade_name") in product_filter or d.get("product") in product_filter]
        
        # Apply country filter
        if "countries" in filters or "country" in filters:
            country_filter = filters.get("countries") or filters.get("country")
            if isinstance(country_filter, str):
                country_filter = [country_filter]
            filtered = [d for d in filtered if d.get("country") in country_filter]
        
        return filtered
    
    def _in_date_range(self, doc: Dict, date_range: Dict) -> bool:
        """Check if document is within date range"""
        doc_date = doc.get("case_created_on") or doc.get("date")
        if not doc_date:
            return True
        
        try:
            if isinstance(doc_date, str):
                doc_date = datetime.fromisoformat(doc_date.replace('Z', '+00:00'))
            
            start = date_range.get("start")
            end = date_range.get("end")
            
            if start:
                if isinstance(start, str):
                    start = datetime.fromisoformat(start.replace('Z', '+00:00'))
                if doc_date < start:
                    return False
            
            if end:
                if isinstance(end, str):
                    end = datetime.fromisoformat(end.replace('Z', '+00:00'))
                if doc_date > end:
                    return False
            
            return True
        except:
            return True

