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
            "monthly_counts": monthly_counts.to_dict()
        }
        
        if current_vs_historical:
            result["temporal_spike"] = current_vs_historical
        
        # Add trend message
        if keyword:
            result["message"] = f"{keyword.capitalize()} reports are {trend_type} over the last {len(monthly_trend)} months."
        
        return result
    
    return {"trend": "stable", "count": len(search_results)}

def detect_anomalies(values: list[float], threshold: float = 2.5) -> list[int]:
    """
    Statistical anomaly detection using z-score
    Enhanced to return detailed anomaly information
    """
    if len(values) < 3:
        return []
    
    mean = np.mean(values)
    std = np.std(values)
    
    if std == 0:
        return []
    
    z_scores = np.abs((values - mean) / std)
    anomalies = np.where(z_scores > threshold)[0].tolist()
    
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
    Enhanced statistical anomaly detection
    Detects outliers with z-scores > 2.5 or p < 0.01
    Returns detailed anomaly information
    """
    if not counts or len(counts) < 3:
        return {"anomalies": [], "summary": "Insufficient data for anomaly detection"}
    
    values = list(counts.values())
    keys = list(counts.keys())
    
    mean = np.mean(values)
    std = np.std(values)
    
    if std == 0:
        return {"anomalies": [], "summary": "No variance detected"}
    
    anomalies = []
    for i, (key, value) in enumerate(counts.items()):
        z_score = abs((value - mean) / std)
        
        # Calculate p-value approximation (two-tailed)
        # Using normal distribution approximation
        from scipy import stats
        p_value = 2 * (1 - stats.norm.cdf(z_score))
        
        if z_score > 2.5 or p_value < 0.01:
            anomalies.append({
                'key': key,
                'value': float(value),
                'z_score': float(z_score),
                'p_value': float(p_value),
                'expected': float(mean),
                'deviation': float(value - mean),
                'severity': 'high' if z_score > 3.0 else 'medium'
            })
    
    return {
        "anomalies": anomalies,
        "summary": f"Found {len(anomalies)} statistical anomalies",
        "threshold": threshold,
        "mean": float(mean),
        "std": float(std)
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

