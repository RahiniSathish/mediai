"""
LangChain Tools for Multi-Agent System
Structured tools that agents can use via LangChain's tool calling interface
"""
from langchain_core.tools import tool
from typing import Optional, Dict, List, Any
import json


@tool
def semantic_search_tool(query: str, filters: Optional[Dict[str, Any]] = None, top_k: int = 50) -> str:
    """
    Perform semantic search on medical inquiry database.
    
    Args:
        query: Natural language search query
        filters: Optional filters (e.g., {"country": "Germany", "trade_name": "Tramadol"})
        top_k: Number of results to return (default: 50)
    
    Returns:
        JSON string with search results including descriptions, metadata, and relevance scores
    """
    from backend.services.search_service import semantic_search
    from backend.services.embedding_service import PGVECTOR_AVAILABLE
    
    try:
        if not PGVECTOR_AVAILABLE:
            return json.dumps({"error": "Vector database not available", "results": []})
        
        filters = filters or {}
        results = semantic_search(query=query, filters=filters, top_k=top_k)
        
        # Format results for LLM consumption
        formatted_results = []
        for i, result in enumerate(results[:top_k]):
            formatted_results.append({
                "rank": i + 1,
                "id": result.get("id", f"result_{i}"),
                "description": result.get("description", "")[:500],  # Truncate for token efficiency
                "relevance_score": result.get("hybrid_score", result.get("similarity_score", 0.0)),
                "metadata": result.get("metadata", {})
            })
        
        return json.dumps({
            "total_results": len(results),
            "results": formatted_results,
            "summary": f"Found {len(results)} relevant inquiries"
        }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e), "results": []})


@tool
def analyze_trends_tool(data: List[Dict[str, Any]], keyword: Optional[str] = None) -> str:
    """
    Analyze temporal trends in medical inquiry data.
    
    Args:
        data: List of inquiry records with metadata
        keyword: Optional keyword to focus analysis on
    
    Returns:
        JSON string with trend analysis including monthly counts, trend direction, and statistics
    """
    from backend.services.analytics_service import analyze_trends
    
    try:
        if not data:
            return json.dumps({"error": "No data provided", "trend": "unknown"})
        
        result = analyze_trends(data, keyword=keyword)
        return json.dumps(result, indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e), "trend": "unknown"})


@tool
def analyze_geographic_patterns_tool(data: List[Dict[str, Any]], keyword: Optional[str] = None) -> str:
    """
    Analyze geographic distribution patterns in medical inquiry data.
    
    Args:
        data: List of inquiry records with country metadata
        keyword: Optional keyword to filter analysis
    
    Returns:
        JSON string with geographic patterns including country distributions and concentrations
    """
    import pandas as pd
    from backend.services.analytics_service import analyze_geographic_patterns, calculate_geographic_baseline_comparison
    
    try:
        if not data:
            return json.dumps({"error": "No data provided"})
        
        # Convert to DataFrame
        df_data = []
        for item in data:
            if item.get('metadata'):
                df_data.append({
                    'country': item['metadata'].get('country', ''),
                    'description': item.get('description', ''),
                    'trade_name': item['metadata'].get('trade_name', '')
                })
        
        if not df_data:
            return json.dumps({"error": "No valid data for geographic analysis"})
        
        df = pd.DataFrame(df_data)
        patterns = analyze_geographic_patterns(df, keyword=keyword)
        
        # Add baseline comparison
        if 'country' in df.columns:
            country_counts = df['country'].value_counts().to_dict()
            total = len(df)
            country_percentages = {k: (v/total)*100 for k, v in country_counts.items()}
            baseline = calculate_geographic_baseline_comparison(country_percentages, total)
            patterns['baseline_comparison'] = baseline
        
        return json.dumps(patterns, indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


@tool
def detect_safety_signals_tool(
    data: List[Dict[str, Any]], 
    analytics_results: Optional[Dict[str, Any]] = None
) -> str:
    """
    Detect safety signals in medical inquiry data.
    
    Args:
        data: List of inquiry records
        analytics_results: Optional analytics results from previous analysis
    
    Returns:
        JSON string with detected safety signals, severity, and recommendations
    """
    try:
        if not data:
            return json.dumps({"safety_signals": [], "message": "No data to analyze"})
        
        # Extract descriptions
        descriptions = [item.get('description', '').lower() for item in data]
        
        # Safety keywords
        safety_keywords = [
            'severe', 'serious', 'adverse', 'side effect', 'allergy', 'allergic',
            'reaction', 'overdose', 'interaction', 'contraindication', 'warning',
            'emergency', 'hospital', 'urgent', 'critical', 'dangerous'
        ]
        
        adverse_events = [
            'dizziness', 'nausea', 'fatigue', 'headache', 'rash', 'itching',
            'bleeding', 'liver', 'kidney', 'heart', 'breathing', 'chest pain',
            'confusion', 'drowsiness', 'fall', 'fainting'
        ]
        
        signals = []
        
        # Check for safety keywords
        keyword_matches = {}
        for keyword in safety_keywords:
            matches = sum(1 for desc in descriptions if keyword in desc)
            if matches > 0:
                keyword_matches[keyword] = matches
        
        # Check for adverse events
        event_matches = {}
        for event in adverse_events:
            matches = sum(1 for desc in descriptions if event in desc)
            if matches > 0:
                event_matches[event] = matches
        
        # Check analytics for temporal spikes
        temporal_spike = None
        if analytics_results and analytics_results.get('temporal', {}).get('temporal_spike'):
            temporal_spike = analytics_results['temporal']['temporal_spike']
        
        if keyword_matches or event_matches or temporal_spike:
            severity = 'high' if temporal_spike or any('severe' in k or 'critical' in k for k in keyword_matches.keys()) else 'medium'
            
            signals.append({
                "type": "safety_concern",
                "severity": severity,
                "keywords_found": keyword_matches,
                "adverse_events": event_matches,
                "temporal_spike": temporal_spike,
                "total_cases": len(data),
                "recommendation": "Review by medical affairs team" if severity == 'high' else "Monitor closely"
            })
        
        return json.dumps({
            "safety_signals": signals,
            "total_signals": len(signals),
            "summary": f"Detected {len(signals)} safety signal(s)"
        }, indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e), "safety_signals": []})


@tool
def extract_symptoms_tool(descriptions: List[str]) -> str:
    """
    Extract and count symptoms mentioned in inquiry descriptions.
    
    Args:
        descriptions: List of inquiry description texts
    
    Returns:
        JSON string with symptom counts and patterns
    """
    from backend.services.analytics_service import extract_symptoms
    
    try:
        if not descriptions:
            return json.dumps({"symptom_counts": {}, "message": "No descriptions provided"})
        
        result = extract_symptoms(descriptions)
        return json.dumps(result, indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e), "symptom_counts": {}})


@tool
def detect_demographic_patterns_tool(data: List[Dict[str, Any]]) -> str:
    """
    Detect demographic patterns in medical inquiry data.
    
    Args:
        data: List of inquiry records with reporter_type metadata
    
    Returns:
        JSON string with demographic patterns and ratios
    """
    import pandas as pd
    from backend.services.analytics_service import detect_demographic_patterns
    
    try:
        if not data:
            return json.dumps({"error": "No data provided"})
        
        df_data = []
        for item in data:
            if item.get('metadata'):
                df_data.append({
                    'reporter_type': item['metadata'].get('reporter_type', ''),
                    'description': item.get('description', '')
                })
        
        if not df_data:
            return json.dumps({"error": "No valid data for demographic analysis"})
        
        df = pd.DataFrame(df_data)
        patterns = detect_demographic_patterns(df)
        
        return json.dumps(patterns, indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


# Tool registry
AGENT_TOOLS = [
    semantic_search_tool,
    analyze_trends_tool,
    analyze_geographic_patterns_tool,
    detect_safety_signals_tool,
    extract_symptoms_tool,
    detect_demographic_patterns_tool
]

def get_tools_for_agent(agent_name: str) -> List:
    """
    Get appropriate tools for a specific agent.
    
    Args:
        agent_name: Name of the agent
    
    Returns:
        List of LangChain tools for that agent
    """
    agent_tool_map = {
        "query_understanding": [],
        "data_retrieval": [semantic_search_tool],
        "analytics": [
            analyze_trends_tool,
            analyze_geographic_patterns_tool,
            extract_symptoms_tool,
            detect_demographic_patterns_tool
        ],
        "safety_signal": [
            detect_safety_signals_tool,
            extract_symptoms_tool
        ],
        "insight_synthesis": []  # Synthesis agent doesn't need tools, it combines results
    }
    
    return agent_tool_map.get(agent_name, [])

