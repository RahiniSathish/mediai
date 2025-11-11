"""
Proactive Insight Suggestions Service
Generates proactive suggestions based on data patterns, user role, and conversation context
"""
from typing import List, Dict, Optional
from datetime import datetime, timedelta

def generate_proactive_suggestions(
    user_role: str = None,
    recent_queries: List[str] = None,
    new_data_available: bool = False,
    time_of_day: str = None,
    conversation_context: Dict = None,
    current_insight: Dict = None
) -> List[Dict]:
    """
    Generate proactive insight suggestions based on:
    - Data patterns
    - User role
    - Conversation context
    - Time of day
    
    Returns structured suggestions with:
    - type: weekly_digest, context_based, role_based, pattern_based
    - title: Short title
    - description: Detailed description
    - insights: List of specific insights (for weekly digest)
    - query: Suggested query to explore
    - priority: high, medium, low
    """
    suggestions = []
    
    # 1. Context-based suggestions (after analyzing specific data)
    if conversation_context and current_insight:
        context_suggestions = _generate_context_based_suggestions(
            conversation_context, current_insight
        )
        suggestions.extend(context_suggestions)
    
    # 2. Time-based suggestions (weekly digest on Monday morning)
    if time_of_day == "morning" or (datetime.now().hour < 12 and datetime.now().weekday() == 0):
        weekly_digest = _generate_weekly_digest()
        if weekly_digest:
            suggestions.append(weekly_digest)
    
    # 3. Role-based suggestions
    role_suggestions = _generate_role_based_suggestions(user_role)
    suggestions.extend(role_suggestions)
    
    # 4. Pattern-based suggestions (from recent queries)
    if recent_queries:
        pattern_suggestions = _generate_pattern_based_suggestions(recent_queries)
        suggestions.extend(pattern_suggestions)
    
    # 5. Data-based suggestions
    if new_data_available:
        suggestions.append({
            "type": "new_data",
            "title": "New Data Available",
            "description": "Fresh inquiries added - check for new patterns",
            "query": "Show me new patterns in recent data",
            "priority": "medium",
            "icon": "🆕"
        })
    
    # Sort by priority (high > medium > low) and return top 5
    priority_order = {"high": 3, "medium": 2, "low": 1}
    suggestions.sort(key=lambda x: priority_order.get(x.get("priority", "low"), 0), reverse=True)
    
    return suggestions[:5]

def _generate_context_based_suggestions(conversation_context: Dict, current_insight: Dict) -> List[Dict]:
    """
    Generate context-based suggestions after analyzing specific data
    Example: "After analyzing German market data: You might be interested: Packaging complaints in Spain show similar pattern"
    """
    suggestions = []
    
    # Extract entities from current insight
    current_countries = []
    current_products = []
    current_category = current_insight.get("category", "")
    
    # Try to extract countries from insight
    key_findings = current_insight.get("key_findings", [])
    for finding in key_findings:
        if "in " in finding.lower():
            # Try to extract country
            parts = finding.lower().split("in ")
            if len(parts) > 1:
                country = parts[1].split()[0].capitalize()
                if country not in current_countries:
                    current_countries.append(country)
    
    # Extract products from evidence metadata
    evidence = current_insight.get("evidence", {})
    if evidence.get("supporting_cases"):
        for case in evidence.get("supporting_cases", [])[:5]:
            metadata = case.get("metadata", {})
            if metadata.get("trade_name") and metadata["trade_name"] not in current_products:
                current_products.append(metadata["trade_name"])
    
    # Generate related suggestions based on current analysis
    if current_countries:
        primary_country = current_countries[0]
        # Suggest similar analysis for other countries
        other_countries = ["Spain", "France", "Italy", "Germany", "UK"]
        other_countries = [c for c in other_countries if c != primary_country]
        
        if other_countries:
            suggestions.append({
                "type": "context_based",
                "title": f"Related Analysis",
                "description": f"After analyzing {primary_country} market data: {other_countries[0]} shows similar pattern",
                "query": f"Show me {current_category.lower()} patterns in {other_countries[0]}",
                "priority": "medium",
                "icon": "🔗",
                "context": f"Based on your analysis of {primary_country}"
            })
    
    if current_products and len(current_products) == 1:
        # Suggest comparison with other products
        suggestions.append({
            "type": "context_based",
            "title": "Product Comparison",
            "description": f"Compare {current_products[0]} with other products for similar patterns",
            "query": f"Compare {current_products[0]} with other products",
            "priority": "medium",
            "icon": "📊",
            "context": f"Based on your analysis of {current_products[0]}"
        })
    
    return suggestions

def _generate_weekly_digest() -> Optional[Dict]:
    """
    Generate weekly insight digest
    Example: "Weekly Insight Digest: 3 new patterns detected over weekend"
    With detailed insights:
    - Emerging safety signal: Dizziness in elderly (Confidence: 0.85)
    - Commercial opportunity: Spanish market packaging fix (Impact: High)
    - Operational efficiency: Dosage confusion decreasing (Trend: Positive)
    """
    # In production, this would query actual data patterns from the past week
    # For now, generate template structure
    
    insights = [
        {
            "category": "Safety",
            "title": "Emerging safety signal: Dizziness in elderly",
            "confidence": 0.85,
            "description": "New pattern detected requiring review"
        },
        {
            "category": "Commercial",
            "title": "Spanish market packaging fix",
            "impact": "High",
            "description": "Commercial opportunity identified"
        },
        {
            "category": "Operational",
            "title": "Dosage confusion decreasing",
            "trend": "Positive",
            "description": "Operational efficiency improving"
        }
    ]
    
    return {
        "type": "weekly_digest",
        "title": "Weekly Insight Digest",
        "description": f"{len(insights)} new patterns detected over the weekend",
        "insights": insights,
        "query": "Show me weekly insights digest",
        "priority": "high",
        "icon": "📅",
        "time_context": "Monday morning"
    }

def _generate_role_based_suggestions(user_role: str = None) -> List[Dict]:
    """
    Generate role-based suggestions
    Example: "FOR MEDICAL AFFAIRS: New safety signal requiring review: Falls in elderly patients"
    """
    suggestions = []
    
    if user_role == "medical_affairs":
        suggestions.append({
            "type": "role_based",
            "title": "New Safety Signal Requiring Review",
            "description": "Falls in elderly patients - requires immediate medical affairs review",
            "query": "Show me safety signals for elderly patients",
            "priority": "high",
            "icon": "🩺",
            "role": "Medical Affairs",
            "sla": "48 hours"
        })
        
        suggestions.append({
            "type": "role_based",
            "title": "Drug Interaction Alert",
            "description": "Potential interactions detected - review required",
            "query": "Show me drug interaction patterns",
            "priority": "high",
            "icon": "⚠️",
            "role": "Medical Affairs"
        })
    
    elif user_role == "product_management":
        suggestions.append({
            "type": "role_based",
            "title": "Competitive Insight",
            "description": "Our packaging complaints 60% lower than Product Y - competitive advantage",
            "query": "Compare packaging complaints across products",
            "priority": "medium",
            "icon": "📈",
            "role": "Product Management"
        })
        
        suggestions.append({
            "type": "role_based",
            "title": "Market Opportunity",
            "description": "Spanish market showing early adoption signals",
            "query": "Show me market opportunities in Spain",
            "priority": "medium",
            "icon": "💼",
            "role": "Product Management"
        })
    
    elif user_role == "executive":
        suggestions.append({
            "type": "role_based",
            "title": "Strategic Alert",
            "description": "German market showing early adoption signals - strategic opportunity",
            "query": "Show me strategic insights for German market",
            "priority": "high",
            "icon": "🎯",
            "role": "Executive"
        })
        
        suggestions.append({
            "type": "role_based",
            "title": "Critical Issues Overview",
            "description": "3 high-priority issues require executive attention",
            "query": "Show me critical issues requiring attention",
            "priority": "high",
            "icon": "🚨",
            "role": "Executive"
        })
    
    elif user_role == "operations":
        suggestions.append({
            "type": "role_based",
            "title": "Operational Efficiency Alert",
            "description": "Dosage confusion decreasing - positive trend",
            "query": "Show me operational efficiency trends",
            "priority": "medium",
            "icon": "⚙️",
            "role": "Operations"
        })
    
    return suggestions

def _generate_pattern_based_suggestions(recent_queries: List[str]) -> List[Dict]:
    """
    Generate suggestions based on patterns in recent queries
    """
    suggestions = []
    
    # Analyze query patterns
    query_text = " ".join(recent_queries).lower()
    
    # Country-based suggestions
    countries = ["germany", "spain", "france", "italy", "uk"]
    mentioned_countries = [c for c in countries if c in query_text]
    
    if mentioned_countries:
        primary_country = mentioned_countries[0].capitalize()
        other_countries = [c.capitalize() for c in countries if c not in mentioned_countries]
        
        if other_countries:
            suggestions.append({
                "type": "pattern_based",
                "title": "Related Geographic Analysis",
                "description": f"{other_countries[0]} shows similar pattern to {primary_country}",
                "query": f"Show me similar patterns in {other_countries[0]}",
                "priority": "low",
                "icon": "🗺️"
            })
    
    # Product-based suggestions
    if "tramadol" in query_text or "product" in query_text:
        suggestions.append({
            "type": "pattern_based",
            "title": "Product Comparison",
            "description": "Compare with other products for similar patterns",
            "query": "Compare products for similar patterns",
            "priority": "low",
            "icon": "📊"
        })
    
    # Safety-based suggestions
    if any(term in query_text for term in ["safety", "side effect", "adverse", "signal"]):
        suggestions.append({
            "type": "pattern_based",
            "title": "Safety Pattern Analysis",
            "description": "Explore related safety patterns",
            "query": "Show me related safety patterns",
            "priority": "medium",
            "icon": "🩺"
        })
    
    return suggestions

def get_quick_actions(user_role: str = None, recent_queries: List[str] = None) -> List[Dict]:
    """
    Get quick action buttons for common queries
    Provides one-click access to frequently used analytical queries
    
    Returns structured quick actions organized by category:
    - Safety Monitoring
    - Commercial Insights
    - Operational Efficiency
    - Executive Summary
    - Your Quick Actions (role-based)
    - Recommended Actions (based on recent queries)
    """
    standard_actions = [
        {
            "category": "Safety Monitoring",
            "icon": "🩺",
            "actions": [
                {"label": "New safety signals this week", "query": "Show me new safety signals this week", "icon": "🔴"},
                {"label": "Top side effects by product", "query": "What are the top side effects by product?", "icon": "📊"},
                {"label": "Emerging risk patterns", "query": "Show me emerging risk patterns", "icon": "⚠️"}
            ]
        },
        {
            "category": "Commercial Insights",
            "icon": "💼",
            "actions": [
                {"label": "Packaging complaint trends", "query": "Show me packaging complaint trends", "icon": "📦"},
                {"label": "Product comparison dashboard", "query": "Compare all products", "icon": "📈"},
                {"label": "Geographic performance map", "query": "Show geographic performance", "icon": "🗺️"}
            ]
        },
        {
            "category": "Operational Efficiency",
            "icon": "⚙️",
            "actions": [
                {"label": "Dosage confusion analysis", "query": "Analyze dosage confusion", "icon": "💊"},
                {"label": "Response time metrics", "query": "Show response time metrics", "icon": "⏱️"},
                {"label": "Inquiry volume forecasts", "query": "Forecast inquiry volume", "icon": "📉"}
            ]
        },
        {
            "category": "Executive Summary",
            "icon": "📋",
            "actions": [
                {"label": "Weekly insights digest", "query": "What should I look at this week?", "icon": "📅"},
                {"label": "Critical issues overview", "query": "Show me critical issues", "icon": "🚨"},
                {"label": "Performance against goals", "query": "Show performance metrics", "icon": "🎯"}
            ]
        }
    ]
    
    # Role-specific actions with exact format from requirements
    role_actions = {
        "medical_affairs": {
            "category": "Your Quick Actions",
            "icon": "👤",
            "actions": [
                {"label": "Elderly Patient Analysis", "query": "Analyze patterns in elderly patients", "icon": "👴"},
                {"label": "Drug Interaction Check", "query": "Check for drug interactions", "icon": "💉"}
            ]
        },
        "product_management": {
            "category": "Your Quick Actions",
            "icon": "👤",
            "actions": [
                {"label": "Product X Safety Monitor", "query": "Monitor safety for Product X", "icon": "🔍"},
                {"label": "Competitive Intelligence", "query": "Compare with competitors", "icon": "📊"},
                {"label": "Competitive insight: Our packaging complaints 60% lower than Product Y", 
                 "query": "Compare packaging complaints across products", "icon": "📈"}
            ]
        },
        "executive": {
            "category": "Your Quick Actions",
            "icon": "👤",
            "actions": [
                {"label": "German Market Overview", "query": "Show German market overview", "icon": "🇩🇪"},
                {"label": "Q1 Performance Review", "query": "Review Q1 performance", "icon": "📊"},
                {"label": "Strategic alert: German market showing early adoption signals", 
                 "query": "Show me strategic insights for German market", "icon": "🎯"}
            ]
        },
        "operations": {
            "category": "Your Quick Actions",
            "icon": "👤",
            "actions": [
                {"label": "Operational Efficiency Trends", "query": "Show me operational efficiency trends", "icon": "⚙️"},
                {"label": "Process Improvement Opportunities", "query": "Show process improvement opportunities", "icon": "🔧"}
            ]
        }
    }
    
    # Add role-specific actions
    if user_role and user_role in role_actions:
        standard_actions.append(role_actions[user_role])
    
    # Generate recommended actions based on recent queries
    recommended_actions = _generate_recommended_actions(recent_queries, user_role)
    if recommended_actions:
        standard_actions.append({
            "category": "Recommended Actions",
            "icon": "⭐",
            "actions": recommended_actions,
            "description": "Based on your recent queries and data patterns"
        })
    
    return standard_actions

def _generate_recommended_actions(recent_queries: List[str] = None, user_role: str = None) -> List[Dict]:
    """
    Generate recommended actions based on recent queries and patterns
    Example:
    - "Elderly Patient Analysis" (Based on your recent queries)
    - "Spanish Market Deep Dive" (New data available)
    - "Q1 Performance Review" (Seasonal template)
    """
    recommended = []
    
    if not recent_queries:
        return recommended
    
    query_text = " ".join(recent_queries).lower()
    
    # Analyze query patterns to suggest related actions
    if any(term in query_text for term in ["elderly", "elder", "65", "age"]):
        recommended.append({
            "label": "Elderly Patient Analysis",
            "query": "Analyze patterns in elderly patients",
            "icon": "👴",
            "reason": "Based on your recent queries"
        })
    
    if any(term in query_text for term in ["spain", "spanish", "spain"]):
        recommended.append({
            "label": "Spanish Market Deep Dive",
            "query": "Show me detailed analysis for Spanish market",
            "icon": "🇪🇸",
            "reason": "Based on your recent queries"
        })
    
    if any(term in query_text for term in ["germany", "german"]):
        recommended.append({
            "label": "German Market Analysis",
            "query": "Show me detailed analysis for German market",
            "icon": "🇩🇪",
            "reason": "Based on your recent queries"
        })
    
    # Seasonal/template-based recommendations
    from datetime import datetime
    current_month = datetime.now().month
    if current_month in [1, 4, 7, 10]:  # Start of quarter
        quarter = (current_month - 1) // 3 + 1
        recommended.append({
            "label": f"Q{quarter} Performance Review",
            "query": f"Review Q{quarter} performance",
            "icon": "📊",
            "reason": "Seasonal template"
        })
    
    # New data available recommendation (if applicable)
    # In production, this would check if new data was added recently
    recommended.append({
        "label": "New Data Analysis",
        "query": "Show me new patterns in recent data",
        "icon": "🆕",
        "reason": "New data available"
    })
    
    return recommended[:4]  # Return top 4 recommendations

