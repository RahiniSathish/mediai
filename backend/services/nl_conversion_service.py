"""
NL to Analytics Conversion Service
Converts natural language queries to analytics requests with chart types
"""
from typing import Dict, Optional

def detect_chart_type(query: str, analysis_type: str, data: Dict) -> str:
    """
    Detect appropriate chart type based on query and analysis
    Matches requirements: Chart Type Intelligence mapping
    """
    query_lower = query.lower()
    
    # Chart Type Intelligence - exact mapping from requirements
    # Order matters: check more specific patterns first
    
    # "Correlation between A and B" → Scatter plot (check before "between" for comparison)
    if any(phrase in query_lower for phrase in ["correlation", "relationship", "scatter", "correlation between"]):
        return "scatter"
    
    # "Trends over time" → Line chart
    if any(phrase in query_lower for phrase in ["trends over time", "trend over time", "over time", "temporal", "increasing", "decreasing", "change over"]):
        return "line"
    
    # "Distribution across regions" → Map or pie chart
    if any(phrase in query_lower for phrase in ["distribution", "across regions", "across countries", "distribution across"]):
        if data.get("geographic"):
            return "map"
        else:
            return "pie"
    
    # "Comparison between X and Y" → Bar chart
    if any(phrase in query_lower for phrase in ["compare", "comparison", "versus", "vs", "between", "compare between"]):
        return "bar"
    
    # "Composition of total" → Stacked bar or treemap
    if any(phrase in query_lower for phrase in ["composition", "breakdown", "parts", "composition of", "breakdown of"]):
        return "stacked_bar"
    
    # Special case: "How many" queries → metric_card
    if query_lower.startswith("how many") or query_lower.startswith("how much"):
        return "metric_card"
    
    # Default based on analysis type
    if analysis_type == "temporal_analysis" or "trend" in query_lower:
        return "line"
    elif analysis_type == "geographic_patterns":
        return "map"
    elif analysis_type == "comparison":
        return "bar"
    else:
        return "bar"

def generate_analytics_request(query: str, intent: str, entities: Dict) -> Dict:
    """
    Generate analytics request from natural language query
    Example: "How many packaging complaints did we get last month?"
    → {
        "database_query": {
            "filters": {"topic": "packaging", "type": "complaint"},
            "date_range": {"start": "2024-02-01", "end": "2024-02-29"},
            "aggregation": "count"
        },
        "visualization": {
            "chart_type": "metric_card",
            "title": "Packaging Complaints - February 2024",
            "comparison": "previous_month"
        }
    }
    """
    query_lower = query.lower()
    
    # Extract topic/concept from query
    topic = None
    if "packaging" in query_lower:
        topic = "packaging"
    elif "dosage" in query_lower:
        topic = "dosage"
    elif "side effect" in query_lower or "adverse" in query_lower:
        topic = "side_effects"
    elif "administration" in query_lower:
        topic = "administration"
    
    # Extract type
    query_type = None
    if "complaint" in query_lower:
        query_type = "complaint"
    elif "inquiry" in query_lower:
        query_type = "inquiry"
    elif "report" in query_lower:
        query_type = "report"
    
    # Determine aggregation
    aggregation = "count"
    if any(word in query_lower for word in ["average", "mean", "avg"]):
        aggregation = "mean"
    elif any(word in query_lower for word in ["sum", "total"]):
        aggregation = "sum"
    
    # Determine filters - match requirements format
    filters = {}
    if topic:
        filters["topic"] = topic
    if query_type:
        filters["type"] = query_type
    
    # Add entity filters
    if "products" in entities and entities["products"]:
        if len(entities["products"]) == 1:
            filters["trade_name"] = entities["products"][0]
        else:
            filters["trade_names"] = entities["products"]
    
    if "countries" in entities and entities["countries"]:
        if len(entities["countries"]) == 1:
            filters["country"] = entities["countries"][0]
        else:
            filters["countries"] = entities["countries"]
    
    # Determine date range
    date_range = None
    comparison = None
    
    if "last month" in query_lower or "previous month" in query_lower:
        # Calculate last month
        from datetime import datetime, timedelta
        today = datetime.now()
        first_day_this_month = today.replace(day=1)
        last_day_last_month = first_day_this_month - timedelta(days=1)
        first_day_last_month = last_day_last_month.replace(day=1)
        date_range = {
            "start": first_day_last_month.strftime("%Y-%m-%d"),
            "end": last_day_last_month.strftime("%Y-%m-%d")
        }
        comparison = "previous_month"
    elif "last quarter" in query_lower or "previous quarter" in query_lower:
        # Calculate last quarter
        from datetime import datetime
        today = datetime.now()
        current_quarter = (today.month - 1) // 3
        last_quarter = (current_quarter - 1) % 4
        year = today.year if current_quarter > 0 else today.year - 1
        start_month = last_quarter * 3 + 1
        end_month = start_month + 2
        last_day = 31 if end_month in [1, 3, 5, 7, 8, 10, 12] else 30 if end_month != 2 else 28
        date_range = {
            "start": f"{year}-{start_month:02d}-01",
            "end": f"{year}-{end_month:02d}-{last_day:02d}"
        }
        comparison = "previous_quarter"
    elif "this month" in query_lower:
        from datetime import datetime
        today = datetime.now()
        first_day_this_month = today.replace(day=1)
        date_range = {
            "start": first_day_this_month.strftime("%Y-%m-%d"),
            "end": today.strftime("%Y-%m-%d")
        }
        comparison = "previous_month"
    
    # Generate title
    title_parts = []
    if topic:
        title_parts.append(topic.replace("_", " ").title())
    if query_type:
        title_parts.append(query_type.title() + "s")
    if date_range:
        # Extract month name from date_range
        from datetime import datetime
        start_date = datetime.strptime(date_range["start"], "%Y-%m-%d")
        month_name = start_date.strftime("%B %Y")
        title_parts.append(f"- {month_name}")
    
    title = " ".join(title_parts) if title_parts else query[:50]
    
    # Detect chart type
    chart_type = detect_chart_type(query, intent, {
        "geographic": bool(entities.get("countries")),
        "products": entities.get("products", [])
    })
    
    return {
        "database_query": {
            "filters": filters,
            "date_range": date_range,
            "aggregation": aggregation
        },
        "visualization": {
            "chart_type": chart_type,
            "title": title,
            "comparison": comparison
        }
    }

