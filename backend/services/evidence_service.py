"""
Source Citation and Evidence Display Service
Categorizes evidence into direct mentions, similar cases, and statistical support
"""
from typing import List, Dict, Optional
from backend.services.search_service import semantic_search

def categorize_evidence_citations(retrieved_data: List[Dict], query: str) -> Dict:
    """
    Categorize evidence into direct mentions, similar cases, and statistical support
    Returns evidence structure with citations ready for display
    
    Example output:
    {
        "direct_mentions": [
            {"case_id": "123", "excerpt": "...", "relevance": 0.95}
        ],
        "similar_cases": [
            {"case_id": "456", "excerpt": "...", "relevance": 0.85}
        ],
        "statistical_support": {
            "total_cases": 37,
            "increase_percentage": 45,
            "p_value": 0.001
        },
        "citations": [
            {"type": "direct", "count": 15, "label": "Direct mentions"},
            {"type": "similar", "count": 22, "label": "Similar cases"},
            {"type": "statistical", "count": 1, "label": "Statistical support"}
        ]
    }
    """
    query_lower = query.lower()
    
    # Extract key terms from query
    key_terms = []
    if "packaging" in query_lower:
        key_terms.append("packaging")
    if "complaint" in query_lower:
        key_terms.append("complaint")
    if "side effect" in query_lower:
        key_terms.extend(["side effect", "adverse"])
    if "dosage" in query_lower:
        key_terms.append("dosage")
    
    direct_mentions = []
    similar_cases = []
    
    # Categorize cases
    for case in retrieved_data:
        description = case.get('description', '').lower()
        relevance = case.get('hybrid_score', case.get('relevance_score', 0.0))
        
        # Check for direct mentions (exact keyword matches)
        is_direct = any(term in description for term in key_terms) if key_terms else False
        
        if is_direct and relevance > 0.7:
            direct_mentions.append({
                "case_id": case.get('id', case.get('case_id', 'unknown')),
                "excerpt": case.get('description', '')[:200],
                "relevance_score": relevance,
                "metadata": case.get('metadata', {}),
                "full_description": case.get('description', '')
            })
        elif relevance > 0.6:
            similar_cases.append({
                "case_id": case.get('id', case.get('case_id', 'unknown')),
                "excerpt": case.get('description', '')[:200],
                "relevance_score": relevance,
                "metadata": case.get('metadata', {}),
                "full_description": case.get('description', '')
            })
    
    # Build citations list
    citations = []
    if direct_mentions:
        citations.append({
            "type": "direct",
            "count": len(direct_mentions),
            "label": f"Direct mentions: {len(direct_mentions)} inquiries"
        })
    if similar_cases:
        citations.append({
            "type": "similar",
            "count": len(similar_cases),
            "label": f"Similar cases: {len(similar_cases)} inquiries"
        })
    
    return {
        "direct_mentions": direct_mentions[:15],  # Top 15 direct mentions
        "similar_cases": similar_cases[:22],  # Top 22 similar cases
        "total_supporting_cases": len(retrieved_data),
        "citations": citations
    }

def format_evidence_with_citations(summary: str, evidence: Dict) -> str:
    """
    Format summary with citation markers (¹²³)
    Example: "Packaging complaints increased 45% in Q1 2024¹²³"
    """
    citations = evidence.get("citations", [])
    
    if not citations:
        return summary
    
    # Add citation markers
    citation_markers = []
    for i, citation in enumerate(citations, 1):
        # Unicode superscript numbers
        superscript_map = {
            1: "¹", 2: "²", 3: "³", 4: "⁴", 5: "⁵",
            6: "⁶", 7: "⁷", 8: "⁸", 9: "⁹", 0: "⁰"
        }
        marker = "".join(superscript_map.get(int(d), d) for d in str(i))
        citation_markers.append(marker)
    
    # Append citations to summary
    formatted_summary = summary
    if citation_markers:
        formatted_summary += "".join(citation_markers)
    
    return formatted_summary

def build_evidence_display(evidence: Dict) -> Dict:
    """
    Build evidence display structure for frontend
    Includes citation details and hover preview data
    """
    citations = evidence.get("citations", [])
    direct_mentions = evidence.get("direct_mentions", [])
    similar_cases = evidence.get("similar_cases", [])
    
    evidence_display = {
        "citation_summary": [],
        "detailed_evidence": []
    }
    
    # Build citation summary
    for i, citation in enumerate(citations, 1):
        superscript_map = {
            1: "¹", 2: "²", 3: "³", 4: "⁴", 5: "⁵"
        }
        marker = superscript_map.get(i, str(i))
        
        evidence_display["citation_summary"].append({
            "marker": marker,
            "type": citation["type"],
            "count": citation["count"],
            "label": citation["label"],
            "cases": direct_mentions if citation["type"] == "direct" else similar_cases[:citation["count"]]
        })
    
    # Build detailed evidence for hover previews
    all_cases = direct_mentions + similar_cases
    for i, case in enumerate(all_cases[:10], 1):  # Top 10 for hover previews
        evidence_display["detailed_evidence"].append({
            "citation_number": i,
            "case_id": case.get("case_id"),
            "excerpt": case.get("excerpt"),
            "full_description": case.get("full_description", case.get("excerpt")),
            "relevance_score": case.get("relevance_score", 0.0),
            "metadata": case.get("metadata", {}),
            "type": "direct" if case in direct_mentions else "similar"
        })
    
    return evidence_display

