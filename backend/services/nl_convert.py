"""
Natural language to chart/visualization conversion
"""
from typing import Dict, Optional


def detect_chart_type(
    query: str,
    category: str,
    context: Dict
) -> str:
    """
    Detect appropriate chart type from query and context
    
    Args:
        query: User query
        category: Insight category
        context: Additional context (geographic, products, etc.)
    
    Returns:
        Chart type: "line", "bar", "pie", "heatmap", "radar", "scatter"
    """
    query_lower = query.lower()
    
    # Geographic queries -> heatmap
    if context.get("geographic") or any(word in query_lower for word in ["country", "geographic", "region", "location", "map"]):
        return "heatmap"
    
    # Comparison queries -> radar or bar
    if any(word in query_lower for word in ["compare", "comparison", "vs", "versus"]):
        if context.get("products") and len(context.get("products", [])) > 1:
            return "radar"
        return "bar"
    
    # Trend/time queries -> line
    if any(word in query_lower for word in ["trend", "over time", "temporal", "month", "week", "day", "change"]):
        return "line"
    
    # Distribution queries -> pie
    if any(word in query_lower for word in ["distribution", "percentage", "share", "proportion", "breakdown"]):
        return "pie"
    
    # Category-specific defaults
    if category == "Safety":
        return "bar"
    elif category == "Commercial":
        return "radar"
    elif category == "Geographic":
        return "heatmap"
    
    # Default
    return "bar"


def generate_analytics_request(
    query: str,
    category: str,
    context: Dict
) -> Dict:
    """
    Generate analytics request structure for visualization
    
    Args:
        query: User query
        category: Insight category
        context: Additional context
    
    Returns:
        Analytics request dictionary with visualization config
    """
    chart_type = detect_chart_type(query, category, context)
    
    request = {
        "query": query,
        "category": category,
        "visualization": {
            "chart_type": chart_type,
            "title": query,
            "x_axis": None,
            "y_axis": None,
            "group_by": None
        },
        "filters": {},
        "aggregation": "count"
    }
    
    # Set axes based on chart type
    if chart_type == "line":
        request["visualization"]["x_axis"] = "date"
        request["visualization"]["y_axis"] = "count"
    elif chart_type == "bar":
        request["visualization"]["x_axis"] = "category"
        request["visualization"]["y_axis"] = "count"
    elif chart_type == "pie":
        request["visualization"]["group_by"] = "category"
    elif chart_type == "heatmap":
        request["visualization"]["x_axis"] = "country"
        request["visualization"]["y_axis"] = "intensity"
    
    # Add filters from context
    if context.get("products"):
        request["filters"]["products"] = context["products"]
    
    if context.get("countries"):
        request["filters"]["countries"] = context["countries"]
    
    return request

