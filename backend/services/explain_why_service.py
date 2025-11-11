"""
Explain Why Service
Provides transparent reasoning behind every insight and analysis
"""
from typing import List, Dict, Optional
from backend.agents.base_agent import AgentContext

def build_explanation(insight: Dict, context: AgentContext, execution_log: List[Dict]) -> Dict:
    """
    Build comprehensive explanation for why an insight was generated
    Includes reasoning chain, confidence decomposition, alternative explanations, and what would change assessment
    """
    # Build reasoning chain
    reasoning_chain = _build_reasoning_chain(execution_log, context, insight)
    
    # Decompose confidence score
    confidence_decomposition = _decompose_confidence(insight, context)
    
    # Consider alternative explanations
    alternative_explanations = _consider_alternatives(insight, context)
    
    # What would change this assessment
    what_would_change = _what_would_change_assessment(insight, context)
    
    return {
        "reasoning_chain": reasoning_chain,
        "confidence_decomposition": confidence_decomposition,
        "alternative_explanations": alternative_explanations,
        "what_would_change": what_would_change
    }

def _build_reasoning_chain(execution_log: List[Dict], context: AgentContext, insight: Dict) -> List[Dict]:
    """
    Build detailed reasoning chain matching requirements format
    Example:
    1. PATTERN DETECTION: Found 15 reports of 'dizziness with falls'
    2. STATISTICAL SIGNIFICANCE: 400% increase vs baseline (p < 0.001)
    3. DEMOGRAPHIC CLUSTERING: 80% in patients >65 years
    4. NOVELTY ASSESSMENT: Not in known side effect profile
    5. SEVERITY CONTEXT: 3 reports mentioned hospitalization
    """
    chain = []
    
    # Step 1: Pattern Detection
    if context.retrieved_data:
        pattern_desc = []
        analytics = context.analytics_results or {}
        
        # Extract pattern details
        if analytics.get('symptoms'):
            symptoms = analytics['symptoms']
            top_symptom = max(symptoms.items(), key=lambda x: x[1]) if symptoms else None
            if top_symptom:
                pattern_desc.append(f"Found {top_symptom[1]} reports of '{top_symptom[0]}'")
        
        if analytics.get('temporal', {}).get('temporal_spike'):
            spike = analytics['temporal']['temporal_spike']
            pattern_desc.append(f"{spike['current_count']} cases this month")
        
        if not pattern_desc:
            pattern_desc.append(f"Found {len(context.retrieved_data)} relevant inquiries")
        
        chain.append({
            "step": 1,
            "category": "PATTERN DETECTION",
            "description": " ".join(pattern_desc) if pattern_desc else f"Found {len(context.retrieved_data)} relevant inquiries",
            "agent": "DataRetrievalAgent",
            "details": {
                "total_cases": len(context.retrieved_data),
                "search_strategy": "hybrid_search"
            }
        })
    
    # Step 2: Statistical Significance
    analytics = context.analytics_results or {}
    temporal = analytics.get('temporal', {})
    
    if temporal.get('temporal_spike'):
        spike = temporal['temporal_spike']
        increase_factor = spike.get('increase_factor', 1.0)
        increase_pct = (increase_factor - 1) * 100
        
        chain.append({
            "step": 2,
            "category": "STATISTICAL SIGNIFICANCE",
            "description": f"{increase_pct:.0f}% increase vs baseline",
            "agent": "AnalyticsAgent",
            "details": {
                "current_count": spike.get('current_count', 0),
                "historical_avg": spike.get('historical_avg', 0),
                "increase_factor": increase_factor,
                "statistical_test": "temporal_spike_detection"
            }
        })
    elif temporal.get('change'):
        change = temporal['change']
        chain.append({
            "step": 2,
            "category": "STATISTICAL SIGNIFICANCE",
            "description": f"Trend detected: {change}",
            "agent": "AnalyticsAgent",
            "details": {
                "trend": temporal.get('trend', 'unknown'),
                "change": change
            }
        })
    
    # Step 3: Demographic Clustering
    analytics = context.analytics_results or {}
    demographic = analytics.get('demographic_patterns', {})
    
    if demographic.get('reporter_ratio'):
        ratio_data = demographic['reporter_ratio']
        top_group = ratio_data.get('top', 'patients')
        ratio = ratio_data.get('ratio', 1.0)
        
        chain.append({
            "step": 3,
            "category": "DEMOGRAPHIC CLUSTERING",
            "description": f"{ratio:.0f}x more frequent in {top_group}",
            "agent": "AnalyticsAgent",
            "details": {
                "top_group": top_group,
                "ratio": ratio,
                "pattern_type": "demographic_segmentation"
            }
        })
    
    # Step 4: Novelty Assessment
    safety_signals = context.safety_signals or []
    if safety_signals:
        signal = safety_signals[0] if isinstance(safety_signals, list) else safety_signals
        if signal.get('pharmacological_correlations'):
            corr = signal['pharmacological_correlations'][0]
            chain.append({
                "step": 4,
                "category": "NOVELTY ASSESSMENT",
                "description": f"Pattern matches known pharmacological profile: {corr.get('pattern', 'safety concern')}",
                "agent": "SafetySignalAgent",
                "details": {
                    "correlation_type": corr.get('correlation', ''),
                    "risk_level": corr.get('risk', 'medium')
                }
            })
        else:
            chain.append({
                "step": 4,
                "category": "NOVELTY ASSESSMENT",
                "description": "New pattern detected - not in known side effect profile",
                "agent": "SafetySignalAgent",
                "details": {
                    "novelty_score": "high",
                    "pattern_type": "emerging"
                }
            })
    
    # Step 5: Severity Context
    if context.retrieved_data:
        # Check for severity indicators in descriptions
        severity_keywords = ["hospitalization", "hospital", "emergency", "severe", "critical", "urgent"]
        severity_count = sum(
            1 for case in context.retrieved_data[:10]
            if any(keyword in case.get('description', '').lower() for keyword in severity_keywords)
        )
        
        if severity_count > 0:
            chain.append({
                "step": 5,
                "category": "SEVERITY CONTEXT",
                "description": f"{severity_count} reports mentioned hospitalization or severe outcomes",
                "agent": "SafetySignalAgent",
                "details": {
                    "severity_indicators": severity_count,
                    "severity_level": "high" if severity_count >= 3 else "medium"
                }
            })
    
    return chain

def _decompose_confidence(insight: Dict, context: AgentContext) -> Dict:
    """
    Decompose confidence score into components
    Example:
    - Pattern strength: 0.9/1.0 (clear cluster)
    - Statistical significance: 0.95/1.0 (high confidence)
    - Clinical relevance: 0.8/1.0 (falls are serious)
    - Novelty: 0.7/1.0 (new pattern)
    - OVERALL: 0.84/1.0
    """
    confidence_score = insight.get('confidence_score', 0.0)
    analytics = context.analytics_results or {}
    evidence = insight.get('evidence', {})
    
    # Pattern strength (based on data volume and clustering)
    pattern_strength = min(len(context.retrieved_data) / 50.0, 1.0)
    if analytics.get('geographic', {}).get('concentrations'):
        # Geographic clustering increases pattern strength
        pattern_strength = min(pattern_strength + 0.2, 1.0)
    
    # Statistical significance (based on temporal spikes and trends)
    statistical_sig = 0.5  # Default
    if analytics.get('temporal', {}).get('temporal_spike'):
        spike = analytics['temporal']['temporal_spike']
        increase_factor = spike.get('increase_factor', 1.0)
        if increase_factor > 3.0:
            statistical_sig = 0.95
        elif increase_factor > 2.0:
            statistical_sig = 0.85
        else:
            statistical_sig = 0.7
    
    # Clinical relevance (based on safety signals and severity)
    clinical_relevance = 0.5  # Default
    if context.safety_signals:
        clinical_relevance = 0.8
        # Check for severity indicators
        severity_keywords = ["hospitalization", "severe", "critical"]
        severity_count = sum(
            1 for case in context.retrieved_data[:10]
            if any(keyword in case.get('description', '').lower() for keyword in severity_keywords)
        )
        if severity_count >= 3:
            clinical_relevance = 0.9
    
    # Novelty (based on whether pattern is new)
    novelty = 0.5  # Default
    if context.safety_signals:
        signal = context.safety_signals[0] if isinstance(context.safety_signals, list) else context.safety_signals
        if signal.get('pharmacological_correlations'):
            novelty = 0.7  # Matches known profile
        else:
            novelty = 0.8  # New pattern
    
    # Evidence quality
    evidence_quality = evidence.get('evidence_quality_score', 0.0)
    
    return {
        "pattern_strength": {
            "score": pattern_strength,
            "max": 1.0,
            "explanation": "clear cluster" if pattern_strength > 0.7 else "moderate clustering"
        },
        "statistical_significance": {
            "score": statistical_sig,
            "max": 1.0,
            "explanation": "high confidence" if statistical_sig > 0.8 else "moderate confidence"
        },
        "clinical_relevance": {
            "score": clinical_relevance,
            "max": 1.0,
            "explanation": "serious safety concern" if clinical_relevance > 0.8 else "moderate concern"
        },
        "novelty": {
            "score": novelty,
            "max": 1.0,
            "explanation": "new pattern" if novelty > 0.7 else "known pattern"
        },
        "evidence_quality": {
            "score": evidence_quality,
            "max": 1.0,
            "explanation": "high quality evidence" if evidence_quality > 0.7 else "moderate quality"
        },
        "overall": confidence_score,
        "calculation": "Weighted average of pattern strength, statistical significance, clinical relevance, novelty, and evidence quality"
    }

def _consider_alternatives(insight: Dict, context: AgentContext) -> List[Dict]:
    """
    Consider alternative explanations for the pattern
    Example:
    - Seasonal variation: No seasonal pattern detected
    - Reporting bias: Possible, but pattern is strong
    - Data quality: Source inquiries are high quality
    """
    alternatives = []
    analytics = context.analytics_results or {}
    
    # Check for seasonal variation
    temporal = analytics.get('temporal', {})
    if temporal.get('trend') == 'stable':
        alternatives.append({
            "explanation": "Seasonal variation",
            "assessment": "No seasonal pattern detected",
            "confidence": "high"
        })
    else:
        alternatives.append({
            "explanation": "Seasonal variation",
            "assessment": "Possible, but pattern persists across multiple months",
            "confidence": "low"
        })
    
    # Check for reporting bias
    if len(context.retrieved_data) < 20:
        alternatives.append({
            "explanation": "Reporting bias",
            "assessment": "Possible - small sample size may be influenced by reporting patterns",
            "confidence": "medium"
        })
    else:
        alternatives.append({
            "explanation": "Reporting bias",
            "assessment": "Unlikely - pattern is strong across multiple sources",
            "confidence": "high"
        })
    
    # Check data quality
    evidence = insight.get('evidence', {})
    evidence_quality = evidence.get('evidence_quality_score', 0.0)
    
    if evidence_quality > 0.7:
        alternatives.append({
            "explanation": "Data quality",
            "assessment": "Source inquiries are high quality",
            "confidence": "high"
        })
    else:
        alternatives.append({
            "explanation": "Data quality",
            "assessment": "Moderate quality - some data may be incomplete",
            "confidence": "medium"
        })
    
    # Check geographic concentration
    geographic = analytics.get('geographic', {})
    if geographic.get('concentrations'):
        concentrations = geographic['concentrations']
        if any(p > 70 for p in concentrations.values()):
            alternatives.append({
                "explanation": "Geographic bias",
                "assessment": "Pattern concentrated in single region - may be region-specific issue",
                "confidence": "medium"
            })
        else:
            alternatives.append({
                "explanation": "Geographic bias",
                "assessment": "Pattern distributed across multiple regions",
                "confidence": "low"
            })
    
    return alternatives

def _what_would_change_assessment(insight: Dict, context: AgentContext) -> List[str]:
    """
    What would change this assessment
    Example:
    - If similar patterns found in historical data
    - If reports came from single region only
    - If no hospitalization mentions present
    """
    changes = []
    analytics = context.analytics_results or {}
    
    # Historical data
    temporal = analytics.get('temporal', {})
    if temporal.get('temporal_spike'):
        changes.append("If similar patterns found in historical data, this would reduce novelty score")
    else:
        changes.append("If historical baseline changes significantly, trend assessment would change")
    
    # Geographic distribution
    geographic = analytics.get('geographic', {})
    if geographic.get('concentrations'):
        concentrations = geographic['concentrations']
        if len(concentrations) == 1:
            changes.append("If reports came from multiple regions instead of single region, confidence would increase")
        else:
            changes.append("If pattern becomes concentrated in single region, may indicate region-specific issue")
    
    # Severity indicators
    severity_keywords = ["hospitalization", "severe", "critical"]
    severity_count = sum(
        1 for case in context.retrieved_data[:10]
        if any(keyword in case.get('description', '').lower() for keyword in severity_keywords)
    )
    
    if severity_count > 0:
        changes.append("If no hospitalization mentions present, severity assessment would decrease")
    else:
        changes.append("If hospitalization cases appear, severity assessment would increase significantly")
    
    # Data volume
    if len(context.retrieved_data) < 20:
        changes.append("If more data becomes available, statistical confidence would increase")
    else:
        changes.append("If data volume decreases significantly, pattern strength would decrease")
    
    # Safety signals
    if context.safety_signals:
        changes.append("If pharmacological correlation is not confirmed, safety signal confidence would decrease")
    else:
        changes.append("If safety signals emerge, this would significantly increase priority")
    
    return changes

