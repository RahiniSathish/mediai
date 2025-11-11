"""
Follow-up Question Handling & Clarification Service
Detects ambiguous queries and generates clarifying questions
"""
from typing import List, Dict, Optional
from backend.services.search_service import semantic_search
from backend.services.analytics_service import analyze_trends

async def detect_ambiguous_query(query: str, insight: Dict) -> Optional[Dict]:
    """
    Detect if query is ambiguous and needs clarification
    Returns clarifying questions if ambiguous, None otherwise
    """
    query_lower = query.lower()
    
    # Check for ambiguous patterns
    ambiguous_patterns = [
        "complaint trends",
        "complaint trend",
        "complaints",
        "trends",
        "issues",
        "problems",
        "concerns",
        "what should",
        "what are",
        "show me"
    ]
    
    is_ambiguous = any(pattern in query_lower for pattern in ambiguous_patterns)
    
    # Check if query lacks specific entities (product, country, symptom)
    has_specific_entity = any(word in query_lower for word in [
        "tramadol", "product", "germany", "spain", "packaging", 
        "dosage", "side effect", "fatigue", "dizziness"
    ])
    
    # If ambiguous and lacks specific entities, generate clarifying questions
    if is_ambiguous and not has_specific_entity:
        return await generate_clarifying_questions(query, insight)
    
    return None

async def generate_clarifying_questions(query: str, insight: Dict) -> Dict:
    """
    Generate clarifying questions based on query type
    Example: "Show me complaint trends" → List complaint types with trends
    """
    query_lower = query.lower()
    
    # If query mentions "complaint trends" or similar
    if "complaint" in query_lower or "complaints" in query_lower:
        return await _generate_complaint_type_clarification(query)
    
    # If query mentions "trends" without specifics
    if "trend" in query_lower and not any(word in query_lower for word in ["side effect", "packaging", "dosage"]):
        return await _generate_trend_type_clarification(query)
    
    # Generic clarification
    return {
        "needs_clarification": True,
        "message": "I found several types of analysis. Which are you most interested in?",
        "options": [
            {"label": "Safety signals and side effects", "query": "Show me safety signals and side effect trends"},
            {"label": "Packaging complaints", "query": "Show me packaging complaint trends"},
            {"label": "Dosage and administration issues", "query": "Show me dosage confusion trends"},
            {"label": "General inquiry trends", "query": "Show me general inquiry trends"}
        ]
    }

async def _generate_complaint_type_clarification(query: str) -> Dict:
    """Generate clarification for complaint types"""
    # Search for different complaint types
    complaint_types = [
        ("packaging", "Packaging complaints"),
        ("dosage", "Dosage confusion"),
        ("side effect", "Side effects"),
        ("administration", "Administration issues")
    ]
    
    options = []
    for keyword, label in complaint_types:
        # Quick search to see if this type exists
        try:
            results = await semantic_search(f"{keyword} complaints", limit=5)
            if results and len(results) > 0:
                # Calculate trend info
                trend_info = "multiple reports"
                if len(results) >= 10:
                    trend_info = "high volume"
                elif len(results) >= 5:
                    trend_info = "moderate volume"
                else:
                    trend_info = "some reports"
                
                options.append({
                    "label": f"{label} ({trend_info})",
                    "query": f"Show me {keyword} complaint trends"
                })
        except Exception as e:
            # If search fails, still include option
            options.append({
                "label": label,
                "query": f"Show me {keyword} complaint trends"
            })
    
    if not options:
        # Fallback options
        options = [
            {"label": "Packaging complaints", "query": "Show me packaging complaint trends"},
            {"label": "Dosage confusion", "query": "Show me dosage confusion trends"},
            {"label": "Side effects", "query": "Show me side effect trends"},
            {"label": "Administration issues", "query": "Show me administration issue trends"}
        ]
    
    return {
        "needs_clarification": True,
        "message": "I found several complaint trends. Which type are you most interested in?",
        "options": options[:4]  # Limit to 4 options
    }

async def _generate_trend_type_clarification(query: str) -> Dict:
    """Generate clarification for trend types"""
    return {
        "needs_clarification": True,
        "message": "I can analyze different types of trends. Which would you like to see?",
        "options": [
            {"label": "Safety signal trends", "query": "Show me safety signal trends"},
            {"label": "Side effect trends", "query": "Show me side effect trends"},
            {"label": "Packaging complaint trends", "query": "Show me packaging complaint trends"},
            {"label": "Geographic distribution trends", "query": "Show me geographic distribution trends"}
        ]
    }

def generate_follow_up_options(selected_analysis: Dict) -> List[Dict]:
    """
    Generate follow-up options after user selects a clarification
    Example: After selecting "Packaging complaints" → Show geographic, product comparison, etc.
    """
    analysis_type = selected_analysis.get("analysis_type", "")
    has_geographic = selected_analysis.get("has_geographic", False)
    has_products = bool(selected_analysis.get("products", []))
    has_temporal = selected_analysis.get("has_temporal", False)
    
    follow_ups = []
    
    # Based on analysis type
    if analysis_type == "temporal_analysis" or has_temporal:
        follow_ups.extend([
            {
                "label": "See the geographic distribution",
                "query": "Show me the geographic distribution",
                "icon": "🌍"
            },
            {
                "label": "Compare with other products",
                "query": "Compare with other products",
                "icon": "📊"
            },
            {
                "label": "View the specific complaint details",
                "query": "Show me the specific complaint details",
                "icon": "📋"
            },
            {
                "label": "Analyze the timing of the increase",
                "query": "Analyze the timing and contributing factors",
                "icon": "⏰"
            }
        ])
    
    if has_geographic:
        follow_ups.append({
            "label": "Map the geographic distribution",
            "query": "Show me geographic distribution map",
            "icon": "🗺️"
        })
    
    if has_products and len(selected_analysis.get("products", [])) == 1:
        follow_ups.append({
            "label": f"Compare {selected_analysis['products'][0]} with other products",
            "query": f"Compare {selected_analysis['products'][0]} with other products",
            "icon": "⚖️"
        })
    
    # General follow-ups
    follow_ups.extend([
        {
            "label": "View underlying inquiries",
            "query": "Show me the underlying data",
            "icon": "📚"
        },
        {
            "label": "Explain why this is important",
            "query": "Explain why this trend is important",
            "icon": "💡"
        }
    ])
    
    return follow_ups[:6]  # Return top 6

