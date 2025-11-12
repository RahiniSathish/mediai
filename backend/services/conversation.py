"""
Conversation context management for chat interface
"""
import uuid
from typing import List, Dict, Optional, Set
from datetime import datetime


class ConversationContext:
    """
    Manages conversation context and history for chat sessions
    """
    
    def __init__(self, session_id: Optional[str] = None):
        self.session_id = session_id or str(uuid.uuid4())
        self.history: List[Dict] = []
        self.current_focus: Optional[Dict] = None
        self.mentioned_entities: Set[str] = set()
        self.last_products: List[str] = []
        self.last_countries: List[str] = []
        self.created_at = datetime.utcnow()
        self.last_updated = datetime.utcnow()
    
    def add_exchange(self, user_query: str, bot_response: Dict):
        """Add a user-bot exchange to conversation history"""
        exchange = {
            "user": user_query,
            "bot": bot_response,
            "timestamp": datetime.utcnow().isoformat()
        }
        self.history.append(exchange)
        self.last_updated = datetime.utcnow()
        
        # Update current focus based on response
        if bot_response:
            self._update_focus(bot_response)
    
    def resolve_reference(self, query: str) -> str:
        """
        Resolve references like "it", "that", "this product" to actual entities
        """
        resolved = query
        
        # Simple reference resolution
        if self.current_focus:
            # Replace "it" with last mentioned product
            if "it" in query.lower() and self.last_products:
                resolved = resolved.replace("it", self.last_products[-1])
                resolved = resolved.replace("It", self.last_products[-1])
            
            # Replace "that product" with last product
            if "that product" in query.lower() and self.last_products:
                resolved = resolved.replace("that product", self.last_products[-1])
                resolved = resolved.replace("That product", self.last_products[-1])
        
        return resolved
    
    def _update_focus(self, response: Dict):
        """Update current focus based on response"""
        # Extract entities from response
        evidence = response.get("evidence", {})
        supporting_cases = evidence.get("supporting_cases", [])
        
        products = set()
        countries = set()
        
        for case in supporting_cases:
            metadata = case.get("metadata", {})
            if metadata.get("trade_name"):
                products.add(metadata["trade_name"])
            if metadata.get("country"):
                countries.add(metadata["country"])
        
        if products:
            self.last_products = list(products)
            self.mentioned_entities.update(products)
        
        if countries:
            self.last_countries = list(countries)
            self.mentioned_entities.update(countries)
        
        # Update current focus
        self.current_focus = {
            "products": self.last_products,
            "countries": self.last_countries,
            "category": response.get("category", ""),
            "analysis_type": response.get("category", "")
        }
    
    def get_follow_up_suggestions(self, context: Dict) -> List[str]:
        """
        Generate follow-up suggestions based on conversation context
        
        Returns list of suggested queries
        """
        suggestions = []
        
        analysis_type = context.get("analysis_type", "")
        geographic = context.get("geographic", False)
        temporal = context.get("temporal", False)
        
        # Category-specific suggestions
        if analysis_type == "Safety":
            suggestions.append("Show me safety trends over time")
            suggestions.append("Which countries have the most safety issues?")
        
        if geographic:
            suggestions.append("Compare across different countries")
            suggestions.append("Show geographic distribution")
        
        if temporal:
            suggestions.append("Show trends for the last 6 months")
            suggestions.append("Compare this month vs last month")
        
        # Product-specific suggestions
        if self.last_products:
            product = self.last_products[0]
            suggestions.append(f"Tell me more about {product}")
            suggestions.append(f"Compare {product} with other products")
        
        return suggestions[:5]  # Limit to 5 suggestions
    
    def get_follow_up_options(self, context: Dict) -> List[Dict]:
        """
        Generate structured follow-up options for UI buttons
        
        Returns list of option dictionaries with label and query
        """
        options = []
        
        analysis_type = context.get("analysis_type", "")
        products = context.get("products", [])
        countries = context.get("countries", [])
        
        # Time-based options
        if context.get("temporal"):
            options.append({
                "label": "Last 30 days",
                "query": "Show trends for the last 30 days",
                "type": "temporal"
            })
            options.append({
                "label": "Compare months",
                "query": "Compare this month vs last month",
                "type": "comparison"
            })
        
        # Geographic options
        if context.get("geographic"):
            options.append({
                "label": "Geographic view",
                "query": "Show geographic distribution",
                "type": "geographic"
            })
        
        # Product-specific options
        if products:
            product = products[0]
            options.append({
                "label": f"More about {product}",
                "query": f"Tell me more about {product}",
                "type": "product_detail"
            })
        
        # Category-specific options
        if analysis_type == "Safety":
            options.append({
                "label": "Safety trends",
                "query": "Show me safety trends over time",
                "type": "safety_trends"
            })
        
        return options[:5]  # Limit to 5 options

