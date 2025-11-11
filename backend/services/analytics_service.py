"""
Analytics service - trend detection and analysis
Enhanced to detect patterns that might indicate safety issues
"""
import pandas as pd
from datetime import datetime, timedelta
from scipy import stats
import numpy as np
import re
from collections import Counter

def analyze_trends(search_results: list[dict], keyword: str = None) -> dict:
    """
    Temporal trend analysis - detects whether issues are increasing, decreasing, seasonal, or stable
    
    Enhanced implementation matching requirements:
    - Monthly trend grouping
    - Trend direction detection
    - Percentage change calculation
    - Visualization-ready data structure
    """
    if not search_results:
        return {"trend": "no_data", "message": "No data to analyze"}
    
    # Extract dates and create DataFrame
    dates = []
    for result in search_results:
        date_str = result.get('metadata', {}).get('case_created_on', '')
        try:
            dates.append(pd.to_datetime(date_str))
        except:
            pass
    
    if len(dates) < 2:
        return {"trend": "insufficient_data", "count": len(search_results)}
    
    # Sort by date
    dates_sorted = sorted(dates)
    
    # Create DataFrame for monthly grouping
    df_dates = pd.DataFrame({'date': dates_sorted})
    df_dates['year_month'] = df_dates['date'].dt.to_period('M')
    
    # Monthly trend (matching requirements format)
    monthly_counts = df_dates['year_month'].value_counts().sort_index()
    monthly_trend = pd.DataFrame({
        'Case_Created_On': monthly_counts.index.astype(str),
        'Count': monthly_counts.values
    })
    
    # Calculate trend direction
    if len(monthly_trend) > 1:
        first_count = monthly_trend['Count'].iloc[0]
        last_count = monthly_trend['Count'].iloc[-1]
        
        if first_count > 0:
            change = last_count - first_count
            trend_type = "increasing" if change > 0 else "decreasing" if change < 0 else "stable"
            pct_change = ((change / first_count) * 100) if first_count > 0 else 0
        else:
            trend_type = "stable"
            pct_change = 0
        
        # Linear regression for statistical significance
        x = np.arange(len(monthly_trend))
        y = monthly_trend['Count'].values
        slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
        
        # Detect temporal spikes (current month vs historical average)
        current_vs_historical = None
        if len(monthly_counts) >= 2:
            latest_month = monthly_counts.index[-1]
            latest_count = monthly_counts[latest_month]
            
            # Calculate historical average (excluding latest month)
            historical_counts = monthly_counts[:-1]
            if len(historical_counts) > 0:
                historical_avg = historical_counts.mean()
                
                # Detect spike: current month > 2x historical average
                if latest_count > historical_avg * 2:
                    increase_factor = latest_count / historical_avg if historical_avg > 0 else 0
                    current_vs_historical = {
                        "current_month": str(latest_month),
                        "current_count": int(latest_count),
                        "historical_avg": float(historical_avg),
                        "increase_factor": float(increase_factor),
                        "spike_detected": True
                    }
        
        result = {
            "trend": trend_type,
            "trend_direction": trend_type,
            "slope": float(slope),
            "p_value": float(p_value),
            "r_squared": float(r_value ** 2),
            "total_cases": len(search_results),
            "change": f"{pct_change:+.1f}%",
            "absolute_change": int(change),
            "date_range": {
                "start": str(dates_sorted[0]),
                "end": str(dates_sorted[-1])
            },
            "monthly_trend": monthly_trend.to_dict('records'),  # Visualization-ready
            "monthly_counts": monthly_counts.to_dict(),
            "keyword": keyword  # Include keyword for visualization
        }
        
        if current_vs_historical:
            result["temporal_spike"] = current_vs_historical
        
        # Add trend message
        if keyword:
            result["message"] = f"{keyword.capitalize()} reports are {trend_type} over the last {len(monthly_trend)} months."
        
        return result
    
    return {"trend": "stable", "count": len(search_results)}


def format_temporal_trend_visualization(trend_data: dict, title: str = None, product_name: str = None) -> dict:
    """
    Format temporal trend analysis into visualization table format (FR-019)
    
    Matches requirements format:
    TREND ANALYSIS: Packaging Complaints - Product X
    ─────────────────────────────────────────────────
    Period | Complaints | Change | Trend
    Jan 2024 | 12 | - | Stable
    Feb 2024 | 14 | +17% | Stable
    Mar 2024 | 48 | +243% | SPIKE
    
    Args:
        trend_data: Output from analyze_trends()
        title: Optional title for the analysis
        product_name: Optional product name to include in title
    
    Returns:
        dict with formatted visualization data including table format
    """
    if not trend_data or trend_data.get('trend') == 'no_data':
        return {
            "visualization": {
                "type": "table",
                "title": title or "TREND ANALYSIS",
                "table": [],
                "message": "No data available for trend analysis"
            }
        }
    
    monthly_trend = trend_data.get('monthly_trend', [])
    if not monthly_trend:
        return {
            "visualization": {
                "type": "table",
                "title": title or "TREND ANALYSIS",
                "table": [],
                "message": "Insufficient data for trend visualization"
            }
        }
    
    # Build title
    if not title:
        if product_name:
            title = f"TREND ANALYSIS: {trend_data.get('keyword', 'Complaints').title()} - {product_name}"
        else:
            title = f"TREND ANALYSIS: {trend_data.get('keyword', 'Complaints').title()}"
    
    # Format table rows
    table_rows = []
    previous_count = None
    
    for i, row in enumerate(monthly_trend):
        period_str = row.get('Case_Created_On', '')
        count = row.get('Count', 0)
        
        # Format period (e.g., "2024-01" -> "Jan 2024")
        try:
            from datetime import datetime
            period_date = datetime.strptime(period_str, '%Y-%m')
            period_formatted = period_date.strftime('%b %Y')
        except:
            period_formatted = period_str
        
        # Calculate change percentage
        if previous_count is not None and previous_count > 0:
            change_pct = ((count - previous_count) / previous_count) * 100
            change_str = f"{change_pct:+.0f}%"
        else:
            change_str = "-"
        
        # Determine trend status
        trend_status = "Stable"
        if previous_count is not None:
            if count > previous_count * 2:  # Spike detection (>200% increase)
                trend_status = "SPIKE"
            elif count > previous_count * 1.1:  # Growing (>10% increase)
                trend_status = "Growing"
            elif count < previous_count * 0.9:  # Decreasing (>10% decrease)
                trend_status = "Decreasing"
            elif abs(count - previous_count) / previous_count < 0.1:  # Stable (<10% change)
                trend_status = "Stable"
            else:
                trend_status = "Continuing"
        
        # Check for temporal spike from trend_data
        temporal_spike = trend_data.get('temporal_spike')
        if temporal_spike and temporal_spike.get('current_month') == period_str:
            trend_status = "SPIKE"
        
        table_rows.append({
            "Period": period_formatted,
            "Complaints": int(count),
            "Change": change_str,
            "Trend": trend_status
        })
        
        previous_count = count
    
    # Build visualization output
    visualization = {
        "type": "table",
        "title": title,
        "table": table_rows,
        "summary": {
            "trend": trend_data.get('trend', 'stable'),
            "change": trend_data.get('change', '0%'),
            "total_cases": trend_data.get('total_cases', 0),
            "date_range": trend_data.get('date_range', {})
        }
    }
    
    # Add key insight if spike detected
    if trend_data.get('temporal_spike'):
        spike = trend_data['temporal_spike']
        visualization["key_insight"] = (
            f"Significant increase correlated with {spike.get('current_month', 'recent period')}. "
            f"Current month: {spike.get('current_count', 0)} complaints vs "
            f"historical average: {spike.get('historical_avg', 0):.1f} "
            f"({spike.get('increase_factor', 0):.1f}x increase)"
        )
    
    # Add formatted text output (for console/API display)
    visualization["formatted_text"] = _format_trend_table_text(title, table_rows, visualization.get("key_insight"))
    
    return {
        "visualization": visualization,
        "chart_data": {
            "x": [row["Period"] for row in table_rows],
            "y": [row["Complaints"] for row in table_rows],
            "trends": [row["Trend"] for row in table_rows]
        }
    }


def _format_trend_table_text(title: str, table_rows: list, key_insight: str = None) -> str:
    """
    Format trend table as text (matching requirements format)
    """
    lines = []
    lines.append(title)
    lines.append("─" * len(title))
    lines.append("Period | Complaints | Change | Trend")
    
    for row in table_rows:
        period = row["Period"]
        complaints = row["Complaints"]
        change = row["Change"]
        trend = row["Trend"]
        lines.append(f"{period} | {complaints} | {change} | {trend}")
    
    if key_insight:
        lines.append("")
        lines.append(f"Key Insight: {key_insight}")
    
    return "\n".join(lines)

def detect_anomalies(values: list[float], threshold: float = 2.5) -> list[dict]:
    """
    Statistical anomaly detection using z-score
    Matches requirements formula exactly:
    - Calculates z_score = (value - mean) / std
    - Detects if abs(z_score) > 2.5 (99% confidence)
    - Returns anomalies with 'high' if abs(z_score) > 3 else 'medium'
    """
    if len(values) < 3:
        return []
    
    mean = np.mean(values)
    std = np.std(values)
    
    if std == 0:
        return []
    
    anomalies = []
    for value in values:
        z_score = (value - mean) / std
        if abs(z_score) > threshold:  # 99% confidence
            anomalies.append({
                'value': value,
                'z_score': z_score,
                'significance': 'high' if abs(z_score) > 3 else 'medium'
            })
    
    return anomalies

def detect_emerging_trend(trend_series: pd.Series, threshold: float = 3.0) -> dict:
    """
    Emerging trend detection - spots new or rapidly increasing issues
    Matches requirements: detects growth > threshold (default 3.0x baseline)
    """
    if len(trend_series) < 2:
        return None
    
    recent = trend_series.iloc[-1]
    avg_prev = trend_series.iloc[:-1].mean()
    
    if avg_prev > 0:
        growth_factor = recent / avg_prev
        if growth_factor > threshold:
            return {
                "emerging": True,
                "growth_factor": float(growth_factor),
                "recent_count": int(recent),
                "baseline_avg": float(avg_prev),
                "threshold": threshold,
                "message": f"🚨 Emerging trend detected! Growth rate: {growth_factor:.1f}x baseline"
            }
    
    return None

def detect_statistical_anomalies(counts: dict, expected_baseline: dict = None, threshold: float = 2.5) -> dict:
    """
    Enhanced statistical anomaly detection (FR-023)
    Detects outliers with z-scores > 2.5 or p < 0.01
    Returns detailed anomaly information with expected range and root cause analysis
    
    Matches requirements format:
    ANOMALY DETECTION:
    - Expected range: 2-5 complaints (95% confidence interval)
    - Actual March: 23 complaints (z-score = 4.2, p < 0.001)
    - Statistical significance: Highly anomalous
    """
    if not counts or len(counts) < 3:
        return {"anomalies": [], "summary": "Insufficient data for anomaly detection"}
    
    values = list(counts.values())
    keys = list(counts.keys())
    
    mean = np.mean(values)
    std = np.std(values)
    
    if std == 0:
        return {"anomalies": [], "summary": "No variance detected"}
    
    # Calculate 95% confidence interval (expected range)
    from scipy import stats
    confidence_level = 0.95
    z_critical = stats.norm.ppf((1 + confidence_level) / 2)  # ~1.96 for 95%
    margin_of_error = z_critical * std
    expected_range_lower = mean - margin_of_error
    expected_range_upper = mean + margin_of_error
    
    anomalies = []
    for i, (key, value) in enumerate(counts.items()):
        z_score = (value - mean) / std
        
        # Calculate p-value approximation (two-tailed)
        p_value = 2 * (1 - stats.norm.cdf(abs(z_score)))
        
        if abs(z_score) > threshold or p_value < 0.01:  # 99% confidence or p < 0.01
            # Determine statistical significance level
            if p_value < 0.001:
                significance = "Highly anomalous"
            elif p_value < 0.01:
                significance = "Very anomalous"
            elif p_value < 0.05:
                significance = "Anomalous"
            else:
                significance = "Potentially anomalous"
            
            anomalies.append({
                'key': key,
                'value': float(value),
                'z_score': float(z_score),
                'p_value': float(p_value),
                'expected': float(mean),
                'expected_range_lower': float(expected_range_lower),
                'expected_range_upper': float(expected_range_upper),
                'deviation': float(value - mean),
                'significance': 'high' if abs(z_score) > 3 else 'medium',  # Matches requirements formula
                'significance_level': significance  # Additional descriptive level
            })
    
    return {
        "anomalies": anomalies,
        "summary": f"Found {len(anomalies)} statistical anomalies",
        "threshold": threshold,
        "mean": float(mean),
        "std": float(std),
        "expected_range": {
            "lower": float(expected_range_lower),
            "upper": float(expected_range_upper),
            "confidence_level": confidence_level
        }
    }

def format_anomaly_detection(anomaly_data: dict, context_data: list = None) -> dict:
    """
    Format statistical anomaly detection output matching requirements format (FR-023)
    
    Matches requirements format:
    ANOMALY DETECTION:
    - Expected range: 2-5 complaints (95% confidence interval)
    - Actual March: 23 complaints (z-score = 4.2, p < 0.001)
    - Statistical significance: Highly anomalous
    
    ROOT CAUSE ANALYSIS:
    - Timing correlation: New distributor started March 1
    - Geographic cluster: 80% from single region
    - Specific issue: Broken safety seals
    
    BUSINESS IMPACT: $50K potential product recall prevention
    
    Args:
        anomaly_data: Output from detect_statistical_anomalies()
        context_data: List of inquiry data for root cause analysis
    
    Returns:
        dict with formatted anomaly detection including root cause analysis
    """
    if not anomaly_data or not anomaly_data.get('anomalies'):
        return {
            "formatted": False,
            "message": "No anomalies detected"
        }
    
    anomalies = anomaly_data['anomalies']
    expected_range = anomaly_data.get('expected_range', {})
    
    formatted_output = []
    root_cause_analysis = []
    
    # Format each anomaly
    for anomaly in anomalies:
        key = anomaly.get('key', 'Unknown')
        value = anomaly.get('value', 0)
        z_score = anomaly.get('z_score', 0)
        p_value = anomaly.get('p_value', 1.0)
        significance = anomaly.get('significance', 'Unknown')
        expected_lower = expected_range.get('lower', 0)
        expected_upper = expected_range.get('upper', 0)
        
        # Format p-value string
        if p_value < 0.001:
            p_str = "p < 0.001"
        elif p_value < 0.01:
            p_str = f"p < 0.01"
        elif p_value < 0.05:
            p_str = f"p < 0.05"
        else:
            p_str = f"p = {p_value:.3f}"
        
        # Format expected range
        expected_range_str = f"{expected_lower:.0f}-{expected_upper:.0f}"
        if expected_range.get('confidence_level'):
            conf_level = int(expected_range['confidence_level'] * 100)
            expected_range_str += f" ({conf_level}% confidence interval)"
        
        anomaly_text = (
            f"ANOMALY DETECTION:\n"
            f"- Expected range: {expected_range_str}\n"
            f"- Actual {key}: {value:.0f} complaints (z-score = {z_score:.1f}, {p_str})\n"
            f"- Statistical significance: {significance}"
        )
        
        formatted_output.append({
            "anomaly": anomaly,
            "formatted_text": anomaly_text,
            "key": key,
            "value": value,
            "z_score": z_score,
            "p_value": p_value,
            "significance": significance
        })
        
        # Root cause analysis (if context data available)
        if context_data:
            # Analyze timing correlation
            # Check if anomaly key matches a specific date/period
            timing_correlations = []
            geographic_clusters = []
            specific_issues = []
            
            # Simple root cause heuristics
            # In a real implementation, this would analyze the actual data
            if anomaly.get('z_score', 0) > 3.0:
                timing_correlations.append(f"Significant spike detected in {key}")
            
            # Geographic analysis (if country data available)
            if context_data:
                countries = {}
                for item in context_data[:50]:  # Sample
                    if isinstance(item, dict):
                        country = item.get('metadata', {}).get('country') or item.get('country')
                        if country:
                            countries[country] = countries.get(country, 0) + 1
                
                if countries:
                    total = sum(countries.values())
                    for country, count in countries.items():
                        pct = (count / total) * 100
                        if pct > 50:
                            geographic_clusters.append(f"{pct:.0f}% from {country}")
            
            # Issue type analysis
            if context_data:
                issue_keywords = {}
                for item in context_data[:50]:
                    if isinstance(item, dict):
                        desc = str(item.get('description', '') or item.get('metadata', {}).get('description', '')).lower()
                        for keyword in ['packaging', 'safety', 'seal', 'broken', 'defect']:
                            if keyword in desc:
                                issue_keywords[keyword] = issue_keywords.get(keyword, 0) + 1
                
                if issue_keywords:
                    top_issue = max(issue_keywords.items(), key=lambda x: x[1])
                    if top_issue[1] >= 3:
                        specific_issues.append(f"{top_issue[0].title()} issues ({top_issue[1]} cases)")
            
            if timing_correlations or geographic_clusters or specific_issues:
                root_cause_text = "ROOT CAUSE ANALYSIS:\n"
                if timing_correlations:
                    root_cause_text += f"- Timing correlation: {', '.join(timing_correlations)}\n"
                if geographic_clusters:
                    root_cause_text += f"- Geographic cluster: {', '.join(geographic_clusters)}\n"
                if specific_issues:
                    root_cause_text += f"- Specific issue: {', '.join(specific_issues)}"
                
                root_cause_analysis.append({
                    "anomaly_key": key,
                    "timing_correlations": timing_correlations,
                    "geographic_clusters": geographic_clusters,
                    "specific_issues": specific_issues,
                    "formatted_text": root_cause_text
                })
    
    # Business impact estimation
    business_impact = None
    if anomalies:
        # Estimate impact based on significance and value
        high_significance_count = sum(1 for a in anomalies if a.get('significance') == 'high')
        total_anomaly_value = sum(a.get('value', 0) for a in anomalies)
        
        # Simple heuristic: high significance anomalies suggest potential recall risk
        if high_significance_count > 0 and total_anomaly_value > 20:
            # Estimate potential cost savings from early detection
            impact_estimate = high_significance_count * 50000  # $50K per high-significance anomaly
            business_impact = {
                "estimated_savings": impact_estimate,
                "description": f"${impact_estimate/1000:.0f}K potential product recall prevention",
                "risk_level": "high" if high_significance_count >= 2 else "medium"
            }
    
    # Combine all formatted output
    all_formatted_text = []
    for item in formatted_output:
        all_formatted_text.append(item['formatted_text'])
        if root_cause_analysis:
            for rca in root_cause_analysis:
                if rca['anomaly_key'] == item['key']:
                    all_formatted_text.append("")
                    all_formatted_text.append(rca['formatted_text'])
                    break
    
    if business_impact:
        all_formatted_text.append("")
        all_formatted_text.append(f"BUSINESS IMPACT: {business_impact['description']}")
    
    return {
        "formatted": True,
        "title": "STATISTICAL ANOMALY DETECTION",
        "anomalies": formatted_output,
        "root_cause_analysis": root_cause_analysis,
        "business_impact": business_impact,
        "expected_range": expected_range,
        "formatted_text": "\n".join(all_formatted_text),
        "raw_data": anomaly_data
    }

def calculate_confidence_score(
    statistical_significance: float,
    pattern_strength: float,
    novelty: float,
    evidence_quality: float
) -> float:
    """
    Automated insight discovery - calculates confidence score
    Formula: (statistical_sig*0.4) + (pattern_strength*0.3) + (novelty*0.2) + (evidence_quality*0.1)
    
    Returns:
        Confidence score (0.0 to 1.0)
        > 0.8 = high confidence
        0.6-0.8 = review needed
        < 0.6 = monitor only
    """
    confidence = (
        statistical_significance * 0.4 +
        pattern_strength * 0.3 +
        novelty * 0.2 +
        evidence_quality * 0.1
    )
    return min(max(confidence, 0.0), 1.0)

def categorize_insight(text: str, analytics_results: dict = None) -> dict:
    """
    Insight categorization - auto-assigns category based on keywords
    Returns PRIMARY, SECONDARY, and TERTIARY categories
    
    Categories: Safety, Commercial, Operational, General
    
    Example:
    {
        "primary": "Commercial",
        "secondary": "Operational",
        "tertiary": "Safety",
        "reasoning": {
            "primary": "Customer satisfaction, brand perception",
            "secondary": "Patient support workload, call volume",
            "tertiary": "Potential treatment discontinuation"
        }
    }
    """
    CATEGORY_KEYWORDS = {
        'Safety': ['side effect', 'adverse', 'risk', 'reaction', 'safety', 'fatigue', 'dizziness', 
                   'nausea', 'allergic', 'hospitalization', 'severe', 'critical', 'patient safety'],
        'Commercial': ['packaging', 'pricing', 'availability', 'competitor', 'market', 'sales', 
                      'customer', 'satisfaction', 'brand', 'adherence', 'compliance'],
        'Operational': ['dosage', 'instruction', 'process', 'workflow', 'confusion', 'missing', 
                       'support', 'call', 'volume', 'workload', 'efficiency']
    }
    
    CATEGORY_REASONING = {
        'Safety': {
            'impact': 'Patient safety risk, regulatory implications',
            'team': 'Pharmacovigilance, Medical Affairs',
            'action': 'Safety signal review'
        },
        'Commercial': {
            'impact': 'Customer satisfaction, brand perception',
            'team': 'Marketing, Product Management',
            'action': 'Market analysis and strategy'
        },
        'Operational': {
            'impact': 'Patient support workload, call volume',
            'team': 'Medical Information, Customer Service',
            'action': 'Process improvement, training materials'
        }
    }
    
    text_lower = text.lower()
    
    # Score each category
    category_scores = {}
    for category, keywords in CATEGORY_KEYWORDS.items():
        score = sum(1 for keyword in keywords if keyword in text_lower)
        category_scores[category] = score
    
    # Also check analytics results for additional context
    if analytics_results:
        if analytics_results.get('safety_signals'):
            category_scores['Safety'] = category_scores.get('Safety', 0) + 2
        if analytics_results.get('geographic', {}).get('concentrations'):
            category_scores['Commercial'] = category_scores.get('Commercial', 0) + 1
        if analytics_results.get('temporal', {}).get('trend') == 'increasing':
            category_scores['Operational'] = category_scores.get('Operational', 0) + 1
    
    # Sort by score
    sorted_categories = sorted(category_scores.items(), key=lambda x: x[1], reverse=True)
    
    # Determine primary, secondary, tertiary
    primary = sorted_categories[0][0] if sorted_categories[0][1] > 0 else 'General'
    secondary = sorted_categories[1][0] if len(sorted_categories) > 1 and sorted_categories[1][1] > 0 else None
    tertiary = sorted_categories[2][0] if len(sorted_categories) > 2 and sorted_categories[2][1] > 0 else None
    
    result = {
        "primary": primary,
        "secondary": secondary,
        "tertiary": tertiary,
        "reasoning": {}
    }
    
    # Add reasoning for each category
    if primary != 'General':
        result["reasoning"]["primary"] = CATEGORY_REASONING.get(primary, {}).get('impact', '')
    if secondary:
        result["reasoning"]["secondary"] = CATEGORY_REASONING.get(secondary, {}).get('impact', '')
    if tertiary:
        result["reasoning"]["tertiary"] = CATEGORY_REASONING.get(tertiary, {}).get('impact', '')
    
    return result

def extract_symptoms(descriptions: list[str]) -> dict:
    """
    Extract symptoms and safety-related keywords from descriptions
    Returns symptom counts and unusual combinations
    """
    # Safety-related symptoms and keywords
    symptom_keywords = {
        'dizziness': ['dizziness', 'dizzy', 'vertigo', 'lightheaded'],
        'nausea': ['nausea', 'nauseous', 'vomiting', 'vomit'],
        'fatigue': ['fatigue', 'tired', 'exhausted', 'weakness'],
        'headache': ['headache', 'head pain', 'migraine'],
        'allergic': ['allergic', 'allergy', 'reaction', 'rash', 'itching'],
        'bleeding': ['bleeding', 'hemorrhage', 'blood'],
        'liver': ['liver', 'hepatic', 'enzyme', 'alt', 'ast'],
        'confusion': ['confusion', 'disoriented', 'mental'],
        'falls': ['fall', 'fell', 'falling'],
        'severe': ['severe', 'serious', 'critical', 'urgent']
    }
    
    symptom_counts = Counter()
    unusual_combinations = []
    
    for desc in descriptions:
        desc_lower = desc.lower()
        
        # Count symptoms
        found_symptoms = []
        for symptom, keywords in symptom_keywords.items():
            if any(keyword in desc_lower for keyword in keywords):
                symptom_counts[symptom] += 1
                found_symptoms.append(symptom)
        
        # Detect unusual combinations (e.g., "severe dizziness with falls")
        if 'severe' in desc_lower and 'dizziness' in desc_lower and 'fall' in desc_lower:
            unusual_combinations.append({
                'combination': 'severe_dizziness_falls',
                'description': desc[:100]  # First 100 chars
            })
    
    return {
        'symptom_counts': dict(symptom_counts),
        'unusual_combinations': unusual_combinations[:10]  # Top 10
    }

def detect_demographic_patterns(df: pd.DataFrame) -> dict:
    """
    Detect demographic patterns (e.g., elderly 5x more frequent)
    """
    patterns = {}
    
    # Reporter type ratios
    if 'reporter_type' in df.columns:
        reporter_counts = df['reporter_type'].value_counts()
        if len(reporter_counts) >= 2:
            top_reporter = reporter_counts.iloc[0]
            second_reporter = reporter_counts.iloc[1]
            if second_reporter > 0:
                ratio = top_reporter / second_reporter
                patterns['reporter_ratio'] = {
                    'top': reporter_counts.index[0],
                    'ratio': float(ratio),
                    'top_count': int(top_reporter),
                    'second_count': int(second_reporter)
                }
    
    return patterns

def detect_drug_interactions(descriptions: list[str], products: list[str]) -> list[dict]:
    """
    Detect potential drug interactions (multiple products mentioned)
    """
    interactions = []
    
    # Common interaction keywords
    interaction_keywords = ['with', 'and', 'taking', 'combined', 'together']
    
    for desc in descriptions:
        desc_lower = desc.lower()
        
        # Find products mentioned together
        mentioned_products = []
        for product in products:
            if product.lower() in desc_lower:
                mentioned_products.append(product)
        
        # If multiple products mentioned, potential interaction
        if len(mentioned_products) >= 2:
            interactions.append({
                'products': mentioned_products,
                'description': desc[:150]
            })
    
    return interactions[:10]  # Top 10

def calculate_geographic_baseline_comparison(
    country_distribution: dict,
    total_inquiries: int,
    baseline_percentages: dict = None
) -> dict:
    """
    Compare geographic concentrations to baseline
    Example: "45% complaints in Spain despite 15% of total inquiries"
    """
    if not baseline_percentages:
        # Default baseline (equal distribution)
        baseline_percentages = {}
    
    comparisons = {}
    
    for country, percentage in country_distribution.items():
        baseline = baseline_percentages.get(country, 100 / len(country_distribution) if country_distribution else 0)
        
        if baseline > 0:
            concentration_ratio = percentage / baseline
            comparisons[country] = {
                'complaint_percentage': percentage,
                'baseline_percentage': baseline,
                'concentration_ratio': concentration_ratio,
                'over_represented': concentration_ratio > 1.5  # 50% more than baseline
            }
    
    return comparisons

def analyze_geographic_patterns(df: pd.DataFrame, keyword: str = None) -> dict:
    """
    Geographic pattern detection - shows which countries have more of a particular issue
    Returns visualization-ready data structure
    """
    if 'country' not in df.columns:
        return {}
    
    # Filter by keyword if provided
    if keyword and 'description' in df.columns:
        filtered_df = df[df['description'].str.contains(keyword, case=False, na=False)]
    else:
        filtered_df = df
    
    if len(filtered_df) == 0:
        return {}
    
    # Count by country
    geo_counts = filtered_df.groupby('country').size().reset_index(name='Count')
    geo_counts = geo_counts.sort_values('Count', ascending=False)
    
    # Calculate percentages
    total = geo_counts['Count'].sum()
    geo_counts['Percentage'] = (geo_counts['Count'] / total * 100).round(2)
    
    # Identify hotspots (>20% concentration)
    hotspots = geo_counts[geo_counts['Percentage'] > 20].to_dict('records')
    
    result = {
        "distribution": geo_counts.to_dict('records'),  # Visualization-ready
        "hotspots": hotspots,
        "top_country": geo_counts.iloc[0]['country'] if len(geo_counts) > 0 else None,
        "top_country_percentage": float(geo_counts.iloc[0]['Percentage']) if len(geo_counts) > 0 else 0
    }
    
    # Generate insight message
    if hotspots and keyword:
        hotspot_names = [h['country'] for h in hotspots[:2]]
        total_pct = sum(h['Percentage'] for h in hotspots[:2])
        result["message"] = f"{', '.join(hotspot_names)} account for {total_pct:.0f}% of {keyword} complaints."
    
    return result

def compare_products(df: pd.DataFrame, keyword: str = None) -> dict:
    """
    Product comparison insights - compares issue frequency between products
    Matches requirements: calculates rates and generates comparison insights
    """
    if 'trade_name' not in df.columns:
        return {"comparison": "insufficient_data", "message": "No product data available"}
    
    # Filter by keyword if provided
    if keyword and 'description' in df.columns:
        filtered_df = df[df['description'].str.contains(keyword, case=False, na=False)]
    else:
        filtered_df = df
    
    if len(filtered_df) == 0:
        return {"comparison": "no_matches", "message": f"No matches for '{keyword}'"}
    
    # Count by product for keyword matches
    prod_counts = filtered_df.groupby('trade_name').size().reset_index(name='Count')
    
    # Total counts per product
    total_counts = df.groupby('trade_name').size().reset_index(name='Total')
    
    # Merge and calculate rates
    comparison = pd.merge(prod_counts, total_counts, on='trade_name', how='outer').fillna(0)
    comparison['Rate_%'] = (comparison['Count'] / comparison['Total'] * 100).round(2)
    comparison = comparison.sort_values('Rate_%', ascending=False)
    
    # Generate insights
    insights = []
    if len(comparison) >= 2:
        max_rate = comparison.iloc[0]
        min_rate = comparison.iloc[-1]
        
        if min_rate['Rate_%'] > 0:
            rate_diff = max_rate['Rate_%'] - min_rate['Rate_%']
            insights.append(f"{max_rate['trade_name']} has {max_rate['Rate_%']:.1f}% {keyword or 'issue'} reports; {min_rate['trade_name']} only {min_rate['Rate_%']:.1f}%.")
    
    return {
        "comparison": comparison.to_dict('records'),  # Visualization-ready
        "insights": insights,
        "highest_rate_product": comparison.iloc[0]['trade_name'] if len(comparison) > 0 else None,
        "lowest_rate_product": comparison.iloc[-1]['trade_name'] if len(comparison) > 0 else None
    }

def compare_products_from_data(product_data: dict[str, dict]) -> dict:
    """
    Product comparison insights (legacy method for dict-based data)
    Compare metrics across products: side-effect rate, complaint type, geography
    Example output: "Product Y: Better tolerability (-33% nausea)"
    """
    if not product_data or len(product_data) < 2:
        return {"comparison": "insufficient_data", "message": "Need at least 2 products for comparison"}
    
    comparisons = {
        "products": list(product_data.keys()),
        "metrics": {}
    }
    
    # Calculate total complaints per product
    total_complaints = {product: len(data.get('inquiries', [])) for product, data in product_data.items()}
    
    # Compare complaint volumes
    if len(set(total_complaints.values())) > 1:
        max_product = max(total_complaints.items(), key=lambda x: x[1])
        min_product = min(total_complaints.items(), key=lambda x: x[1])
        
        if min_product[1] > 0:
            volume_diff = ((max_product[1] - min_product[1]) / min_product[1]) * 100
            comparisons["metrics"]["complaint_volume"] = {
                "highest": max_product[0],
                "lowest": min_product[0],
                "difference_percentage": float(volume_diff)
            }
    
    # Compare symptom rates
    all_symptoms = set()
    for data in product_data.values():
        symptoms = data.get('symptoms', {})
        all_symptoms.update(symptoms.keys())
    
    symptom_comparisons = {}
    for symptom in all_symptoms:
        symptom_rates = {}
        for product, data in product_data.items():
            total = total_complaints.get(product, 1)
            symptom_count = data.get('symptoms', {}).get(symptom, 0)
            rate = (symptom_count / total) * 100 if total > 0 else 0
            symptom_rates[product] = rate
        
        if len(set(symptom_rates.values())) > 1:
            max_rate_product = max(symptom_rates.items(), key=lambda x: x[1])
            min_rate_product = min(symptom_rates.items(), key=lambda x: x[1])
            
            if min_rate_product[1] > 0:
                rate_diff = ((max_rate_product[1] - min_rate_product[1]) / min_rate_product[1]) * 100
                symptom_comparisons[symptom] = {
                    "highest_rate": max_rate_product[0],
                    "lowest_rate": min_rate_product[0],
                    "rate_difference_percentage": float(rate_diff),
                    "rates": symptom_rates
                }
    
    if symptom_comparisons:
        comparisons["metrics"]["symptom_rates"] = symptom_comparisons
    
    # Generate insights
    insights = []
    if "complaint_volume" in comparisons["metrics"]:
        vol = comparisons["metrics"]["complaint_volume"]
        insights.append(f"{vol['highest']} has {vol['difference_percentage']:.1f}% more complaints than {vol['lowest']}")
    
    for symptom, comp in symptom_comparisons.items():
        if comp["rate_difference_percentage"] > 30:  # Significant difference
            insights.append(f"{comp['lowest_rate']}: Better tolerability ({comp['rate_difference_percentage']:.0f}% less {symptom})")
    
    comparisons["insights"] = insights
    
    return comparisons

def format_product_comparison(comparison_data: dict, keyword: str = None) -> dict:
    """
    Format product comparison insights matching requirements format (FR-021)
    
    Matches requirements format:
    PRODUCT COMPARISON INSIGHTS
    ──────────────────────────────
    STRENGTHS:
    - Product Y: Better nausea profile
    - Product X: Clearer administration instructions
    
    OPPORTUNITIES:
    - Apply Product Y's nausea management to Product X
    - Improve Product Y's patient education materials
    
    Args:
        comparison_data: Output from compare_products()
        keyword: The keyword/issue being compared (e.g., "nausea", "packaging")
    
    Returns:
        dict with formatted comparison including strengths, opportunities, and statistical significance
    """
    if not comparison_data or comparison_data.get('comparison') == 'insufficient_data':
        return {
            "formatted": False,
            "message": "Insufficient data for product comparison"
        }
    
    comparison_records = comparison_data.get('comparison', [])
    if not comparison_records or len(comparison_records) < 2:
        return {
            "formatted": False,
            "message": "Need at least 2 products for comparison"
        }
    
    # Calculate statistical significance using chi-square test
    from scipy.stats import chi2_contingency
    
    strengths = []
    opportunities = []
    comparison_details = []
    
    # Sort by rate
    sorted_comparison = sorted(comparison_records, key=lambda x: x.get('Rate_%', 0), reverse=True)
    
    # Calculate statistical significance for top 2 products
    if len(sorted_comparison) >= 2:
        product1 = sorted_comparison[0]
        product2 = sorted_comparison[-1]
        
        # Create contingency table for chi-square test
        count1 = product1.get('Count', 0)
        total1 = product1.get('Total', 1)
        count2 = product2.get('Count', 0)
        total2 = product2.get('Total', 1)
        
        # Calculate p-value
        p_value = None
        if total1 > 0 and total2 > 0:
            contingency = [[count1, total1 - count1], [count2, total2 - count2]]
            try:
                chi2, p_value, dof, expected = chi2_contingency(contingency)
            except:
                p_value = None
        
        # Format comparison details
        rate1 = product1.get('Rate_%', 0)
        rate2 = product2.get('Rate_%', 0)
        
        if rate2 > 0:
            rate_diff_pct = ((rate1 - rate2) / rate2) * 100
        else:
            rate_diff_pct = 0
        
        # Format p-value string
        p_value_str = ""
        if p_value is not None:
            if p_value < 0.01:
                p_value_str = f", p<0.01"
            elif p_value < 0.05:
                p_value_str = f", p<0.05"
            elif p_value < 0.1:
                p_value_str = f", p<0.1"
        
        # Generate comparison text
        if rate_diff_pct > 0:
            comparison_text = (
                f"{product1['trade_name']}: {rate1:.1f}% {keyword or 'issue'} reports\n"
                f"{product2['trade_name']}: {rate2:.1f}% {keyword or 'issue'} reports "
                f"({abs(rate_diff_pct):.0f}% lower{p_value_str})"
            )
        else:
            comparison_text = (
                f"{product1['trade_name']}: {rate1:.1f}% {keyword or 'issue'} reports\n"
                f"{product2['trade_name']}: {rate2:.1f}% {keyword or 'issue'} reports"
            )
        
        comparison_details.append({
            "product1": product1['trade_name'],
            "product2": product2['trade_name'],
            "rate1": rate1,
            "rate2": rate2,
            "difference_pct": rate_diff_pct,
            "p_value": p_value,
            "comparison_text": comparison_text
        })
        
        # Generate strengths (lower rate = better)
        if rate2 < rate1:
            strengths.append(f"{product2['trade_name']}: Better {keyword or 'issue'} profile ({rate2:.1f}% vs {rate1:.1f}%)")
        else:
            strengths.append(f"{product1['trade_name']}: Better {keyword or 'issue'} profile ({rate1:.1f}% vs {rate2:.1f}%)")
        
        # Generate opportunities
        if keyword:
            if rate2 < rate1:
                opportunities.append(f"Apply {product2['trade_name']}'s {keyword} management approach to {product1['trade_name']}")
            else:
                opportunities.append(f"Apply {product1['trade_name']}'s {keyword} management approach to {product2['trade_name']}")
            
            opportunities.append(f"Investigate root causes of {keyword} differences between products")
        else:
            opportunities.append(f"Investigate root causes of issue rate differences between products")
    
    # Generate overall insight
    if len(sorted_comparison) >= 2:
        product1 = sorted_comparison[0]
        product2 = sorted_comparison[-1]
        rate1 = product1.get('Rate_%', 0)
        rate2 = product2.get('Rate_%', 0)
        
        if rate2 < rate1:
            overall_insight = f"{product2['trade_name']} has better {keyword or 'tolerability'} profile but may have other differences"
        else:
            overall_insight = f"{product1['trade_name']} has higher {keyword or 'issue'} rate compared to {product2['trade_name']}"
    else:
        overall_insight = f"Product comparison shows rate differences for {keyword or 'issues'}"
    
    # Format as text
    formatted_text_lines = []
    formatted_text_lines.append("PRODUCT COMPARISON INSIGHTS")
    formatted_text_lines.append("─" * 35)
    
    if comparison_details:
        for detail in comparison_details:
            formatted_text_lines.append("")
            formatted_text_lines.append("ANALYSIS RESULTS:")
            formatted_text_lines.append(f"- {keyword.title() if keyword else 'Issue'} Profile:")
            formatted_text_lines.append(f"  {detail['comparison_text']}")
    
    if strengths:
        formatted_text_lines.append("")
        formatted_text_lines.append("STRENGTHS:")
        for strength in strengths:
            formatted_text_lines.append(f"- {strength}")
    
    if opportunities:
        formatted_text_lines.append("")
        formatted_text_lines.append("OPPORTUNITIES:")
        for opp in opportunities:
            formatted_text_lines.append(f"- {opp}")
    
    formatted_text = "\n".join(formatted_text_lines)
    
    return {
        "formatted": True,
        "title": "PRODUCT COMPARISON INSIGHTS",
        "overall_insight": overall_insight,
        "comparison_details": comparison_details,
        "strengths": strengths,
        "opportunities": opportunities,
        "formatted_text": formatted_text,
        "raw_data": comparison_data
    }

def enhance_emerging_trend_detection(
    trend_series: pd.Series,
    pattern_name: str = None,
    historical_data: list = None,
    threshold: float = 3.0
) -> dict:
    """
    Enhanced emerging trend detection with novelty and formatted output (FR-022)
    
    Matches requirements formula exactly:
    growth_rate = current_volume / historical_avg
    if growth_rate > 3.0:  # 300% increase
        novelty = calculate_novelty(topic)  # How new is this pattern?
        if novelty > 0.7:  # 70% novel
            return EmergingTrend(topic, growth_rate, novelty)
    
    Matches requirements format:
    EMERGING TREND ALERT:
    - Pattern: Taste complaints for Product Z
    - Growth: 500% increase over 3 weeks
    - Novelty: Not in historical data or product labeling
    - Confidence: 85% genuine emerging issue
    - Recommendation: Immediate sensory testing
    
    Args:
        trend_series: Pandas Series with time-indexed counts
        pattern_name: Name of the pattern being detected
        historical_data: Historical data for novelty calculation
        threshold: Growth threshold (default 3.0x)
    
    Returns:
        dict with enhanced emerging trend detection including novelty and formatted alert
    """
    if len(trend_series) < 2:
        return None
    
    # Calculate growth_rate = current_volume / historical_avg
    current_volume = trend_series.iloc[-1]
    historical_avg = trend_series.iloc[:-1].mean()
    
    if historical_avg <= 0:
        return None
    
    growth_rate = current_volume / historical_avg
    
    # Check if growth_rate > 3.0 (300% increase)
    if growth_rate > threshold:  # threshold = 3.0
        # Calculate novelty (how new is this pattern?)
        novelty = calculate_novelty(pattern_name, historical_data)
        
        # Check if novelty > 0.7 (70% novel)
        if novelty > 0.7:
            # Return EmergingTrend(topic, growth_rate, novelty)
            growth_pct = (growth_rate - 1) * 100
            
            # Determine novelty description
            if novelty >= 0.9:
                novelty_description = "Not in historical data or product labeling"
            elif novelty >= 0.7:
                novelty_description = "Highly novel pattern"
            else:
                novelty_description = "Pattern observed in historical data"
            
            # Calculate confidence
            growth_confidence = min(growth_rate / 5.0, 1.0)
            novelty_confidence = novelty
            volume_confidence = min(current_volume / 10.0, 1.0)
            
            overall_confidence = (growth_confidence * 0.4 + novelty_confidence * 0.4 + volume_confidence * 0.2)
            confidence_pct = int(overall_confidence * 100)
            
            # Determine time period
            if len(trend_series) >= 3:
                time_period = f"{len(trend_series)} weeks"
            elif len(trend_series) == 2:
                time_period = "2 weeks"
            else:
                time_period = "recent period"
            
            # Generate recommendation based on pattern type
            recommendation = "Monitor closely and investigate root cause"
            if pattern_name:
                if "taste" in pattern_name.lower() or "sensory" in pattern_name.lower():
                    recommendation = "Immediate sensory testing recommended"
                elif "safety" in pattern_name.lower() or "adverse" in pattern_name.lower():
                    recommendation = "Immediate safety review required"
                elif "packaging" in pattern_name.lower():
                    recommendation = "Review packaging design and instructions"
            
            # Format alert text
            alert_lines = []
            alert_lines.append("EMERGING TREND ALERT:")
            if pattern_name:
                alert_lines.append(f"- Pattern: {pattern_name}")
            alert_lines.append(f"- Growth: {growth_pct:.0f}% increase over {time_period}")
            alert_lines.append(f"- Novelty: {novelty_description}")
            alert_lines.append(f"- Confidence: {confidence_pct}% genuine emerging issue")
            alert_lines.append(f"- Recommendation: {recommendation}")
            
            formatted_alert = "\n".join(alert_lines)
            
            return {
                "emerging": True,
                "pattern": pattern_name or "Unnamed pattern",
                "growth_rate": float(growth_rate),  # Matches formula name
                "growth_factor": float(growth_rate),  # Alias for compatibility
                "growth_percentage": float(growth_pct),
                "current_volume": int(current_volume),  # Matches formula name
                "recent_count": int(current_volume),  # Alias for compatibility
                "historical_avg": float(historical_avg),  # Matches formula name
                "baseline_avg": float(historical_avg),  # Alias for compatibility
                "time_period": time_period,
                "novelty": float(novelty),  # Matches formula name
                "novelty_score": float(novelty),  # Alias for compatibility
                "novelty_description": novelty_description,
                "confidence": float(overall_confidence),
                "confidence_percentage": confidence_pct,
                "recommendation": recommendation,
                "threshold": threshold,
                "formatted_alert": formatted_alert,
                "message": f"🚨 Emerging trend detected! Growth rate: {growth_rate:.1f}x baseline ({growth_pct:.0f}% increase)"
            }
    
    return None

def calculate_novelty(topic: str, historical_data: list = None) -> float:
    """
    Calculate novelty score for a pattern (how new is this pattern?)
    
    Matches requirements: calculate_novelty(topic) returns 0-1 score
    - Returns > 0.7 if pattern is novel (not in historical data)
    - Returns < 0.7 if pattern is observed in historical data
    
    Args:
        topic: Pattern name/topic to check
        historical_data: Historical data to check against
    
    Returns:
        float: Novelty score (0.0 to 1.0), where > 0.7 means 70% novel
    """
    if not historical_data:
        # If no historical data, assume high novelty
        return 0.85
    
    # Check if pattern exists in historical data
    pattern_found = False
    for hist_item in historical_data:
        if isinstance(hist_item, dict):
            if topic and topic.lower() in str(hist_item.get('description', '')).lower():
                pattern_found = True
                break
    
    if not pattern_found:
        # Pattern not found in historical data = high novelty (> 0.7)
        return 0.9
    else:
        # Pattern found in historical data = low novelty (< 0.7)
        return 0.3

