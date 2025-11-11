"""
Data Retrieval Agent
RAG-powered contextual data fetching

Purpose: Fetches relevant inquiry records using semantic search (RAG)
- Takes filters from QueryUnderstandingAgent
- Performs semantic search across all inquiries
- Returns inquiry records for analysis
- Does NOT analyze patterns (that's AnalyticsAgent's job)

Example:
    Query: "Are doctors confused about dosage instructions?"
    Filters: {"reporter_type": "HCP"}
    Returns: List of HCP inquiry records about dosage confusion
"""
from backend.agents.base_agent import BaseAgent, AgentContext, AgentResult
from backend.services.search_service import semantic_search
from backend.services.embedding_service import PGVECTOR_AVAILABLE

class DataRetrievalAgent(BaseAgent):
    """
    Retrieves relevant inquiries based on query understanding
    Uses semantic search (RAG) to find meaning-based matches
    
    Responsibility: Data fetching (NOT pattern analysis)
    - Applies filters from QueryUnderstandingAgent
    - Performs semantic search
    - Returns inquiry records
    - Pattern analysis is done by AnalyticsAgent
    """
    
    def __init__(self):
        super().__init__("DataRetrievalAgent")
    
    async def execute(self, context: AgentContext) -> AgentResult:
        """Retrieve relevant data based on query and filters"""
        try:
            # Use filters from query understanding - ensure we have filters
            filters = context.filters.copy() if context.filters else {}
            
            # Also check if filters are in output from previous agent
            if not filters and hasattr(context, 'metadata') and 'filters' in context.metadata:
                filters = context.metadata['filters'].copy()
            
            # Debug: Log filters being used
            if filters:
                print(f"DataRetrievalAgent: Using filters: {filters}")
            
            # Perform semantic search
            if PGVECTOR_AVAILABLE:
                results = semantic_search(
                    query=context.query,
                    filters=filters,
                    top_k=50  # Get more results for analysis
                )
            else:
                # Fallback: return empty results with message
                results = [{
                    'id': 'no-embeddings',
                    'description': 'Embeddings not available. Install: pip install psycopg2-binary sentence-transformers and configure DATABASE_URL',
                    'metadata': {}
                }]
            
            # Update context with retrieved data
            updates = {
                "retrieved_data": results
            }
            
            # Also update context directly to ensure it's set
            context.retrieved_data = results
            
            return AgentResult(
                agent_name=self.name,
                success=True,
                output={
                    "total_matches": len(results),
                    "results": results[:20],  # Return top 20 for display
                    "filters_applied": filters
                },
                context_updates=updates,
                confidence=0.85 if results else 0.3
            )
            
        except Exception as e:
            return AgentResult(
                agent_name=self.name,
                success=False,
                output={},
                error=str(e),
                confidence=0.0
            )

