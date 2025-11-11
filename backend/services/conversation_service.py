"""
Conversation Context Manager
Handles multi-turn conversation context maintenance
"""
from typing import List, Dict, Optional
from datetime import datetime

class ConversationContext:
    """Maintains conversation history and context"""
    
    def __init__(self, session_id: str = None):
        self.session_id = session_id or f"session_{datetime.now().timestamp()}"
        self.history: List[Dict] = []
        self.current_focus: Optional[Dict] = None
        self.mentioned_entities: set = set()
        self.last_analysis_type: Optional[str] = None
        self.last_products: List[str] = []
        self.last_countries: List[str] = []
        self.last_timeframe: Optional[Dict] = None
    
    def add_exchange(self, user_query: str, bot_response: Dict):
        """Add a user-bot exchange to history"""
        exchange = {
            "timestamp": datetime.now().isoformat(),
            "user": user_query,
            "bot": bot_response,
            "entities": bot_response.get("entities", {}),
            "intent": bot_response.get("intent"),
            "analysis_type": bot_response.get("analysis_type")
        }
        self.history.append(exchange)
        
        # Update current focus
        self._update_focus(bot_response)
    
    def _update_focus(self, bot_response: Dict):
        """Update current conversation focus"""
        entities = bot_response.get("entities", {})
        
        # Update mentioned entities
        if "products" in entities:
            self.last_products = entities["products"]
            self.mentioned_entities.update(entities["products"])
        
        if "countries" in entities:
            self.last_countries = entities["countries"]
            self.mentioned_entities.update(entities["countries"])
        
        # Update analysis type
        if bot_response.get("analysis_type"):
            self.last_analysis_type = bot_response["analysis_type"]
        
        # Update timeframe if present
        if bot_response.get("timeframe"):
            self.last_timeframe = bot_response["timeframe"]
        
        # Update current focus - match requirements structure
        self.current_focus = {
            "topic": bot_response.get("title", bot_response.get("primary_topic", "")),
            "primary_topic": bot_response.get("primary_topic", bot_response.get("title", "")),
            "products": self.last_products,
            "countries": self.last_countries,
            "analysis_type": self.last_analysis_type,
            "timeframe": self.last_timeframe
        }
    
    def resolve_reference(self, query: str) -> str:
        """Resolve references like 'that', 'it', 'what about' to full context"""
        query_lower = query.lower()
        
        # If query references previous context with "what about" or "how about"
        if any(word in query_lower for word in ["what about", "how about"]):
            if self.current_focus:
                # Extract the new part (e.g., "in Germany" from "What about in Germany?")
                # Case-insensitive removal
                import re
                new_part = re.sub(r'what about|how about', '', query, flags=re.IGNORECASE).replace("?", "").strip()
                
                # Build context from previous focus
                context_parts = []
                
                # Add analysis type context (e.g., "side effect trends")
                if self.current_focus.get("topic"):
                    # Extract key topic words
                    topic = self.current_focus.get("topic", "")
                    if "trend" in topic.lower() or "side effect" in topic.lower():
                        context_parts.append("side effect trends")
                    elif "comparison" in topic.lower():
                        context_parts.append("comparison")
                    elif "packaging" in topic.lower():
                        context_parts.append("packaging complaints")
                
                # Add products
                if self.last_products:
                    context_parts.append(f"for {', '.join(self.last_products)}")
                
                # Add countries if not already in new_part
                if self.last_countries and "in " not in new_part.lower():
                    context_parts.append(f"in {', '.join(self.last_countries)}")
                
                # Combine: new_part + context
                if new_part:
                    # If new_part adds location, append it
                    if "in " in new_part.lower():
                        # Remove "in" from context if new_part has it
                        context_parts = [p for p in context_parts if not p.startswith("in ")]
                        return f"{' '.join(context_parts)} {new_part}".strip()
                    else:
                        return f"{new_part} {' '.join(context_parts)}".strip()
                else:
                    return " ".join(context_parts)
        
        # If query uses "that" or "it" (e.g., "Compare that with Product Y")
        if any(word in query_lower for word in ["that", "it"]):
            if self.current_focus:
                # Build context from previous focus
                context_parts = []
                
                # Add analysis type context
                if self.current_focus.get("topic"):
                    topic = self.current_focus.get("topic", "")
                    if "trend" in topic.lower() or "side effect" in topic.lower():
                        context_parts.append("side effect trends")
                    elif "comparison" in topic.lower():
                        context_parts.append("comparison")
                
                # Add products
                if self.last_products:
                    context_parts.append(f"for {', '.join(self.last_products)}")
                
                # Add countries
                if self.last_countries:
                    context_parts.append(f"in {', '.join(self.last_countries)}")
                
                # Replace "that" or "it" with context
                resolved = query
                if "that" in query_lower:
                    resolved = query.replace("that", " ".join(context_parts))
                elif "it" in query_lower:
                    resolved = query.replace("it", " ".join(context_parts))
                
                return resolved.strip()
        
        # Handle "underlying data" or "source data" - refers to last analysis
        if any(phrase in query_lower for phrase in ["underlying data", "source data", "show me the data", "the data"]):
            if self.current_focus:
                context_parts = []
                
                # Add what was analyzed
                if self.current_focus.get("topic"):
                    topic = self.current_focus.get("topic", "")
                    if "comparison" in topic.lower():
                        context_parts.append("source inquiries for comparison")
                    elif "trend" in topic.lower():
                        context_parts.append("source inquiries for trends")
                    else:
                        context_parts.append("source inquiries")
                
                # Add products
                if self.last_products:
                    context_parts.append(f"for {', '.join(self.last_products)}")
                
                # Add countries
                if self.last_countries:
                    context_parts.append(f"in {', '.join(self.last_countries)}")
                
                return " ".join(context_parts)
        
        return query
    
    def get_follow_up_suggestions(self, current_analysis: Dict) -> List[str]:
        """Generate follow-up suggestions based on current analysis"""
        suggestions = []
        
        analysis_type = current_analysis.get("analysis_type", "")
        has_geographic = bool(current_analysis.get("geographic"))
        has_temporal = bool(current_analysis.get("temporal"))
        has_products = bool(self.last_products)
        has_countries = bool(self.last_countries)
        
        # Based on analysis type - match requirements format
        if analysis_type == "temporal_analysis" or has_temporal:
            suggestions.extend([
                "See geographic breakdown",
                "Compare with historical data",
                "Analyze contributing factors",
                "View underlying inquiries"
            ])
        
        # Based on data characteristics
        if has_geographic:
            suggestions.append("Map the geographic distribution")
            suggestions.append("Compare geographic patterns over time")
        
        if has_products and len(self.last_products) == 1:
            suggestions.append(f"Compare {self.last_products[0]} with other products")
        
        if has_products and len(self.last_products) > 1:
            suggestions.append("Compare across products")
        
        if has_countries and len(self.last_countries) == 1:
            suggestions.append(f"Show trends for other countries")
        
        # General suggestions
        suggestions.extend([
            "Explain why this is important",
            "Show source evidence",
            "What actions should be taken?"
        ])
        
        return suggestions[:6]  # Return top 6
    
    def get_follow_up_options(self, current_analysis: Dict) -> List[Dict]:
        """
        Generate follow-up options with labels and queries (for buttons)
        Returns list of dicts with label, query, and optional icon
        """
        from backend.services.clarification_service import generate_follow_up_options
        
        # Prepare analysis context
        analysis_context = {
            "analysis_type": current_analysis.get("analysis_type", ""),
            "has_geographic": bool(current_analysis.get("geographic")),
            "has_temporal": bool(current_analysis.get("temporal")),
            "products": self.last_products,
            "countries": self.last_countries
        }
        
        return generate_follow_up_options(analysis_context)
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for storage"""
        return {
            "session_id": self.session_id,
            "history": self.history,
            "current_focus": self.current_focus,
            "mentioned_entities": list(self.mentioned_entities),
            "last_analysis_type": self.last_analysis_type,
            "last_products": self.last_products,
            "last_countries": self.last_countries
        }
    
    @classmethod
    def from_dict(cls, data: Dict):
        """Create from dictionary"""
        context = cls(data.get("session_id"))
        context.history = data.get("history", [])
        context.current_focus = data.get("current_focus")
        context.mentioned_entities = set(data.get("mentioned_entities", []))
        context.last_analysis_type = data.get("last_analysis_type")
        context.last_products = data.get("last_products", [])
        context.last_countries = data.get("last_countries", [])
        return context

