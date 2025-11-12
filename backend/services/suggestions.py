"""
Proactive suggestions and quick actions for chat interface
"""
from typing import List, Dict, Optional
from datetime import datetime


def generate_proactive_suggestions(
    user_role: Optional[str] = None,
    recent_queries: Optional[List[str]] = None,
    time_of_day: Optional[str] = None,
    conversation_context: Optional[Dict] = None,
    current_insight: Optional[Dict] = None
) -> List[Dict]:
    """
    Generate proactive insight suggestions based on context
    
    Args:
        user_role: User's role (e.g., "safety_analyst", "product_manager")
        recent_queries: List of recent user queries
        time_of_day: "morning", "afternoon", "evening"
        conversation_context: Current conversation context
        current_insight: Current insight being viewed
    
    Returns:
        List of suggestion dictionaries with title, query, and priority
    """
    suggestions = []
    
    # Role-based suggestions
    if user_role == "safety_analyst":
        suggestions.append({
            "title": "Critical Safety Signals",
            "query": "Show me critical safety signals from the last week",
            "priority": "high",
            "category": "Safety"
        })
        suggestions.append({
            "title": "New Safety Trends",
            "query": "What are the emerging safety trends?",
            "priority": "medium",
            "category": "Safety"
        })
    
    elif user_role == "product_manager":
        suggestions.append({
            "title": "Product Performance Overview",
            "query": "Compare product performance across regions",
            "priority": "high",
            "category": "Commercial"
        })
        suggestions.append({
            "title": "Market Trends",
            "query": "Show me market trends for the last quarter",
            "priority": "medium",
            "category": "Commercial"
        })
    
    # Time-based suggestions
    hour = datetime.now().hour
    if hour < 12:  # Morning
        suggestions.append({
            "title": "Overnight Activity",
            "query": "Show me new inquiries from the last 24 hours",
            "priority": "high",
            "category": "General"
        })
    
    # Context-based suggestions
    if conversation_context:
        current_focus = conversation_context.get("current_focus")
        if current_focus and current_focus.get("products"):
            product = current_focus["products"][0]
            suggestions.append({
                "title": f"Deep Dive: {product}",
                "query": f"Show me detailed analysis for {product}",
                "priority": "medium",
                "category": "Product Analysis"
            })
    
    # Insight-based follow-ups
    if current_insight:
        category = current_insight.get("category", "")
        if category == "Safety":
            suggestions.append({
                "title": "Related Safety Issues",
                "query": "Show me related safety issues",
                "priority": "medium",
                "category": "Safety"
            })
    
    # Default suggestions if none generated
    if not suggestions:
        suggestions = [
            {
                "title": "Recent Activity",
                "query": "Show me recent inquiries",
                "priority": "medium",
                "category": "General"
            },
            {
                "title": "Top Insights",
                "query": "What are the top insights?",
                "priority": "medium",
                "category": "General"
            }
        ]
    
    return suggestions[:5]  # Limit to 5 suggestions


def get_quick_actions(
    user_role: Optional[str] = None,
    recent_queries: Optional[List[str]] = None
) -> List[Dict]:
    """
    Get quick action buttons for common tasks
    
    Returns:
        List of quick action dictionaries
    """
    actions = [
        {
            "label": "Safety Overview",
            "query": "Show me safety overview",
            "icon": "shield",
            "category": "Safety"
        },
        {
            "label": "Geographic Analysis",
            "query": "Show geographic distribution",
            "icon": "map",
            "category": "Geographic"
        },
        {
            "label": "Trend Analysis",
            "query": "Show trends over time",
            "icon": "trending",
            "category": "Temporal"
        },
        {
            "label": "Product Comparison",
            "query": "Compare products",
            "icon": "compare",
            "category": "Commercial"
        }
    ]
    
    # Role-specific actions
    if user_role == "safety_analyst":
        actions.insert(0, {
            "label": "Critical Alerts",
            "query": "Show critical safety alerts",
            "icon": "alert",
            "category": "Safety"
        })
    
    return actions

