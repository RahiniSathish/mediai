"""
Explanation generation for insights - "Explain Why" functionality
"""
from typing import Dict, List, Optional
from backend.models.schemas import AgentContext


def build_explanation(
    insight: Dict,
    context: Optional[AgentContext] = None,
    execution_log: Optional[List[Dict]] = None
) -> Dict:
    """
    Build comprehensive explanation for why an insight was generated
    
    Args:
        insight: The insight dictionary
        context: Agent context used to generate insight
        execution_log: Execution log from agents
    
    Returns:
        Explanation dictionary with reasoning chain, confidence decomposition, etc.
    """
    explanation = {
        "reasoning_chain": [],
        "confidence_decomposition": {},
        "alternative_explanations": [],
        "what_would_change": [],
        "data_sources": [],
        "assumptions": []
    }
    
    # Build reasoning chain from execution log
    if execution_log:
        for step in execution_log:
            explanation["reasoning_chain"].append({
                "step": step.get("step", ""),
                "agent": step.get("agent", ""),
                "action": _describe_agent_action(step),
                "input": step.get("input", ""),
                "output": step.get("output", ""),
                "status": step.get("status", "completed")
            })
    
    # Decompose confidence score
    confidence = insight.get("confidence_score", 0.0)
    explanation["confidence_decomposition"] = {
        "overall": confidence,
        "data_quality": min(1.0, confidence + 0.1),  # Assume good data quality
        "pattern_strength": confidence,
        "sample_size": _calculate_sample_size_score(insight),
        "consistency": confidence
    }
    
    # Extract data sources
    evidence = insight.get("evidence", {})
    supporting_cases = evidence.get("supporting_cases", [])
    
    if supporting_cases:
        explanation["data_sources"] = [
            {
                "type": "inquiry_data",
                "count": len(supporting_cases),
                "description": f"Found {len(supporting_cases)} supporting cases"
            }
        ]
    
    # Generate alternative explanations
    explanation["alternative_explanations"] = _generate_alternatives(insight)
    
    # What would change assessment
    explanation["what_would_change"] = _assess_what_would_change(insight, supporting_cases)
    
    # Extract assumptions
    explanation["assumptions"] = _extract_assumptions(insight, context)
    
    return explanation


def _describe_agent_action(step: Dict) -> str:
    """Describe what the agent did in this step"""
    agent = step.get("agent", "")
    action = step.get("action", "")
    
    if "QueryUnderstanding" in agent:
        return "Analyzed user query to extract intent, entities, and filters"
    elif "DataRetrieval" in agent:
        matches = step.get("matches", 0)
        return f"Retrieved {matches} relevant cases from database"
    elif "Analytics" in agent:
        return "Performed statistical analysis on retrieved data"
    elif "SafetySignal" in agent:
        signals = step.get("signals_detected", 0)
        return f"Detected {signals} safety signals"
    elif "InsightSynthesis" in agent:
        return "Synthesized findings into coherent insight"
    
    return action or "Processed data"


def _calculate_sample_size_score(insight: Dict) -> float:
    """Calculate confidence score based on sample size"""
    evidence = insight.get("evidence", {})
    supporting_cases = evidence.get("supporting_cases", [])
    count = len(supporting_cases)
    
    if count >= 100:
        return 1.0
    elif count >= 50:
        return 0.8
    elif count >= 20:
        return 0.6
    elif count >= 10:
        return 0.4
    else:
        return 0.2


def _generate_alternatives(insight: Dict) -> List[Dict]:
    """Generate alternative explanations for the insight"""
    alternatives = []
    
    category = insight.get("category", "")
    summary = insight.get("summary", "")
    
    # Alternative interpretation based on category
    if category == "Safety":
        alternatives.append({
            "explanation": "The pattern might be due to reporting bias rather than actual safety issues",
            "likelihood": "low",
            "evidence": "Would require additional data to verify"
        })
    
    # Alternative based on sample size
    evidence = insight.get("evidence", {})
    supporting_cases = evidence.get("supporting_cases", [])
    if len(supporting_cases) < 20:
        alternatives.append({
            "explanation": "The pattern might not be statistically significant due to small sample size",
            "likelihood": "medium",
            "evidence": f"Only {len(supporting_cases)} cases found"
        })
    
    return alternatives


def _assess_what_would_change(insight: Dict, supporting_cases: List[Dict]) -> List[Dict]:
    """Assess what would change the insight"""
    changes = []
    
    count = len(supporting_cases)
    
    if count < 50:
        changes.append({
            "factor": "More data",
            "impact": "Would increase confidence in the pattern",
            "description": f"Currently based on {count} cases. More data would strengthen the finding."
        })
    
    # Geographic factors
    countries = set()
    for case in supporting_cases:
        metadata = case.get("metadata", {})
        if metadata.get("country"):
            countries.add(metadata["country"])
    
    if len(countries) < 3:
        changes.append({
            "factor": "Geographic diversity",
            "impact": "Would make findings more generalizable",
            "description": f"Currently limited to {len(countries)} countries"
        })
    
    return changes


def _extract_assumptions(insight: Dict, context: Optional[AgentContext]) -> List[str]:
    """Extract assumptions made during insight generation"""
    assumptions = []
    
    evidence = insight.get("evidence", {})
    supporting_cases = evidence.get("supporting_cases", [])
    
    if len(supporting_cases) < 20:
        assumptions.append("Small sample size - pattern may not be representative")
    
    if not context or not context.retrieved_data:
        assumptions.append("Analysis based on available data only")
    
    assumptions.append("Data quality and completeness assumed")
    
    return assumptions

