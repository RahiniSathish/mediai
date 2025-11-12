"""
Query clarification and ambiguity detection
"""
from typing import Dict, Optional, List


def detect_ambiguous_query(
    query: str,
    preliminary_insight: Optional[Dict] = None
) -> Optional[Dict]:
    """
    Detect if query is ambiguous and needs clarification
    
    Args:
        query: User query
        preliminary_insight: Preliminary insight result (if available)
    
    Returns:
        Clarification dictionary with questions, or None if query is clear
    """
    query_lower = query.lower()
    
    # Check for ambiguous pronouns
    ambiguous_pronouns = ["it", "that", "this", "they", "them"]
    has_pronoun = any(pronoun in query_lower for pronoun in ambiguous_pronouns)
    
    # Check for vague terms
    vague_terms = ["things", "stuff", "issues", "problems", "data"]
    has_vague = any(term in query_lower for term in vague_terms)
    
    # Check if preliminary insight has low confidence
    low_confidence = False
    if preliminary_insight:
        confidence = preliminary_insight.get("confidence_score", 1.0)
        if confidence < 0.5:
            low_confidence = True
    
    # If query is very short and vague
    if len(query.split()) < 3 and (has_vague or has_pronoun):
        return {
            "needs_clarification": True,
            "reason": "query_too_vague",
            "questions": [
                "What specific aspect would you like to analyze?",
                "Which product or category are you interested in?",
                "What time period are you looking at?"
            ]
        }
    
    # If query has pronoun but no context
    if has_pronoun and not preliminary_insight:
        return {
            "needs_clarification": True,
            "reason": "missing_context",
            "questions": [
                "What are you referring to?",
                "Which product or category?",
                "What specific information do you need?"
            ]
        }
    
    # If confidence is very low
    if low_confidence:
        return {
            "needs_clarification": True,
            "reason": "low_confidence",
            "questions": [
                "Could you be more specific?",
                "What exactly are you looking for?",
                "Which product or category?"
            ]
        }
    
    # Query is clear
    return None


def generate_follow_up_options(
    query: str,
    context: Optional[Dict] = None
) -> List[Dict]:
    """
    Generate follow-up clarification options
    
    Args:
        query: Original query
        context: Conversation context
    
    Returns:
        List of clarification option dictionaries
    """
    options = []
    
    # Product clarification
    if "product" in query.lower() or "compare" in query.lower():
        options.append({
            "label": "Which product?",
            "type": "product_selection",
            "options": ["All products", "Product A", "Product B"]
        })
    
    # Time period clarification
    if "trend" in query.lower() or "time" in query.lower():
        options.append({
            "label": "What time period?",
            "type": "time_period",
            "options": ["Last 7 days", "Last 30 days", "Last 3 months", "Last year"]
        })
    
    # Category clarification
    if not any(cat in query.lower() for cat in ["safety", "commercial", "efficacy"]):
        options.append({
            "label": "What category?",
            "type": "category",
            "options": ["Safety", "Commercial", "Efficacy", "All"]
        })
    
    return options

