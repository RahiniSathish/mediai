"""
Analytics Agent
Multi-dimensional pattern detection (temporal, geographic, demographic)

Purpose: Detects patterns across multiple dimensions
- Temporal patterns (trends over time, increases/decreases)
- Geographic patterns (country distributions, concentrations)
- Demographic patterns (reporter type, age groups)
- Cross-dimensional patterns (product-country, symptom-demographic)

Note: This agent detects PATTERNS, not safety concerns.
Safety evaluation is done by SafetySignalAgent.

Example patterns detected:
- Temporal: "Reports increased 300% in Q3"
- Geographic: "45% of complaints in Spain"
- Demographic: "Elderly patients report 5x more frequently"
- Cross-dimensional: "Headache in Germany among females aged 40-55"
"""
from backend.agents.base_agent import BaseAgent, AgentContext, AgentResult
from backend.services.analytics_service import (
    analyze_trends,
    detect_anomalies,
    detect_statistical_anomalies,
    format_anomaly_detection,
    detect_emerging_trend,
    enhance_emerging_trend_detection,
    extract_symptoms,
    detect_demographic_patterns,
    detect_drug_interactions,
    calculate_geographic_baseline_comparison,
    analyze_geographic_patterns,
    compare_products,
    format_product_comparison,
    calculate_confidence_score,
    categorize_insight
)
import pandas as pd
from collections import Counter

class AnalyticsAgent(BaseAgent):
    """
    Analyzes data across multiple dimensions to find meaningful patterns
    
    Detects:
    - Temporal patterns (trends over time, increases/decreases)
    - Geographic patterns (country distributions, concentrations)
    - Demographic patterns (reporter type distributions)
    - Cross-dimensional patterns (product-country, symptom-demographic combinations)
    
    Does NOT evaluate safety (that's SafetySignalAgent's job)
    Provides pattern statistics that SafetySignalAgent can evaluate
    """
    
    def __init__(self):
        super().__init__("AnalyticsAgent")
    
    async def execute(self, context: AgentContext) -> AgentResult:
        """Analyze retrieved data for patterns"""
        try:
            if not context.retrieved_data:
                return AgentResult(
                    agent_name=self.name,
                    success=False,
                    output={},
                    error="No data retrieved",
                    confidence=0.0
                )
            
            # Convert to DataFrame for analysis
            df_data = []
            descriptions = []
            for item in context.retrieved_data:
                if item.get('metadata'):
                    desc = item.get('description', '')
                    df_data.append({
                        'description': desc,
                        'trade_name': item['metadata'].get('trade_name', ''),
                        'country': item['metadata'].get('country', ''),
                        'reporter_type': item['metadata'].get('reporter_type', ''),
                        'case_created_on': item['metadata'].get('case_created_on', '')
                    })
                    descriptions.append(desc)
            
            if not df_data:
                return AgentResult(
                    agent_name=self.name,
                    success=False,
                    output={},
                    error="No valid data for analysis",
                    confidence=0.0
                )
            
            df = pd.DataFrame(df_data)
            
            # Perform multi-dimensional analysis
            analytics_results = {}
            
            # 1. Temporal Analysis (Enhanced: detects spikes vs historical average)
            if 'case_created_on' in df.columns and len(df) > 0:
                try:
                    df['case_created_on'] = pd.to_datetime(df['case_created_on'], errors='coerce')
                    df_clean = df.dropna(subset=['case_created_on'])
                    if len(df_clean) > 0:
                        # Extract keyword from query if available
                        keyword = None
                        if context.query:
                            # Simple keyword extraction (can be enhanced)
                            query_lower = context.query.lower()
                            symptom_keywords = ['fatigue', 'dizziness', 'nausea', 'headache', 'packaging', 'allergic', 'side effect', 'adverse']
                            for kw in symptom_keywords:
                                if kw in query_lower:
                                    keyword = kw
                                    break
                        
                        # Always try to analyze trends, even with minimal data
                        trend_result = analyze_trends(context.retrieved_data, keyword=keyword)
                        if trend_result:
                            analytics_results['temporal'] = trend_result
                            
                            # Detect emerging trends (only if we have monthly counts)
                            if trend_result.get('monthly_counts') and len(trend_result['monthly_counts']) > 1:
                                try:
                                    monthly_series = pd.Series(trend_result['monthly_counts'])
                                    # Use enhanced detection with pattern name
                                    keyword = None
                                    if context.query:
                                        query_lower = context.query.lower()
                                        symptom_keywords = ['taste', 'sensory', 'safety', 'adverse', 'packaging', 'fatigue', 'dizziness', 'nausea']
                                        for kw in symptom_keywords:
                                            if kw in query_lower:
                                                keyword = kw
                                                break
                                    
                                    emerging = enhance_emerging_trend_detection(
                                        monthly_series,
                                        pattern_name=keyword or context.query,
                                        historical_data=context.retrieved_data[:50] if context.retrieved_data else None,
                                        threshold=3.0
                                    )
                                    if emerging:
                                        analytics_results['emerging_trend'] = emerging
                                except Exception:
                                    # Fallback to basic detection
                                    try:
                                        emerging = detect_emerging_trend(monthly_series, threshold=3.0)
                                        if emerging:
                                            analytics_results['emerging_trend'] = emerging
                                    except:
                                        pass  # Skip if can't detect emerging trend
                    else:
                        # Even without dates, provide basic temporal info
                        analytics_results['temporal'] = {
                            'trend': 'stable',
                            'message': f'Found {len(df)} inquiries, but insufficient date data for trend analysis',
                            'total_cases': len(df)
                        }
                except Exception as e:
                    # Provide fallback temporal info
                    analytics_results['temporal'] = {
                        'trend': 'unknown',
                        'message': f'Found {len(df)} inquiries, but temporal analysis failed: {str(e)[:100]}',
                        'total_cases': len(df)
                    }
            
            # 2. Geographic Patterns (Enhanced: baseline comparison + visualization-ready)
            if 'country' in df.columns:
                country_counts = df['country'].value_counts().to_dict()
                total = len(df)
                country_percentages = {k: (v/total)*100 for k, v in country_counts.items()}
                
                # Calculate baseline comparison
                baseline_comparison = calculate_geographic_baseline_comparison(
                    country_percentages,
                    total
                )
                
                # Enhanced geographic analysis with keyword filtering
                keyword = None
                if context.query:
                    query_lower = context.query.lower()
                    symptom_keywords = ['fatigue', 'dizziness', 'nausea', 'headache', 'packaging', 'allergic']
                    for kw in symptom_keywords:
                        if kw in query_lower:
                            keyword = kw
                            break
                
                geo_patterns = analyze_geographic_patterns(df, keyword=keyword)
                
                analytics_results['geographic'] = {
                    'distribution': country_percentages,
                    'concentrations': {k: v for k, v in country_percentages.items() if v > 20},  # >20% concentration
                    'baseline_comparison': baseline_comparison,
                    **geo_patterns  # Add visualization-ready data
                }
            
            # 3. Product Patterns + Comparison
            if 'trade_name' in df.columns:
                product_counts = df['trade_name'].value_counts().to_dict()
                analytics_results['products'] = product_counts
                
                # Product comparison analysis
                keyword = None
                if context.query:
                    query_lower = context.query.lower()
                    symptom_keywords = ['fatigue', 'dizziness', 'nausea', 'headache', 'packaging', 'allergic']
                    for kw in symptom_keywords:
                        if kw in query_lower:
                            keyword = kw
                            break
                
                product_comparison = compare_products(df, keyword=keyword)
                if product_comparison.get('comparison'):
                    analytics_results['product_comparison'] = product_comparison
                    
                    # Format product comparison with requirements format
                    formatted_comparison = format_product_comparison(product_comparison, keyword=keyword)
                    if formatted_comparison.get('formatted'):
                        analytics_results['product_comparison_formatted'] = formatted_comparison
            
            # 4. Reporter Type Patterns (Enhanced: demographic ratios)
            if 'reporter_type' in df.columns:
                reporter_counts = df['reporter_type'].value_counts().to_dict()
                analytics_results['reporter_types'] = reporter_counts
                
                # Detect demographic patterns (e.g., elderly 5x more frequent)
                demographic_patterns = detect_demographic_patterns(df)
                if demographic_patterns:
                    analytics_results['demographic_patterns'] = demographic_patterns
            
            # 5. Symptom Extraction (NEW: detects symptoms and unusual combinations)
            if descriptions:
                symptom_analysis = extract_symptoms(descriptions)
                if symptom_analysis.get('symptom_counts'):
                    analytics_results['symptoms'] = symptom_analysis['symptom_counts']
                if symptom_analysis.get('unusual_combinations'):
                    analytics_results['unusual_combinations'] = symptom_analysis['unusual_combinations']
            
            # 6. Drug Interaction Detection (NEW: detects multiple products mentioned)
            if 'trade_name' in df.columns and descriptions:
                products = df['trade_name'].unique().tolist()
                interactions = detect_drug_interactions(descriptions, products)
                if interactions:
                    analytics_results['potential_interactions'] = interactions
            
            # 7. Cross-Dimensional Patterns (Enhanced: symptom-demographic-product combinations)
            cross_patterns = []
            if 'country' in df.columns and 'trade_name' in df.columns:
                # Product-country combinations
                product_country = df.groupby(['trade_name', 'country']).size().to_dict()
                cross_patterns.append({
                    'type': 'product_country',
                    'patterns': product_country
                })
            
            # Symptom-product combinations
            if descriptions and 'trade_name' in df.columns:
                symptom_product = {}
                symptom_analysis = extract_symptoms(descriptions)
                if symptom_analysis.get('symptom_counts'):
                    for idx, row in df.iterrows():
                        product = row.get('trade_name', '')
                        desc = row.get('description', '').lower()
                        for symptom in symptom_analysis['symptom_counts'].keys():
                            symptom_keywords = {
                                'dizziness': ['dizziness', 'dizzy'],
                                'nausea': ['nausea', 'nauseous'],
                                'fatigue': ['fatigue', 'tired'],
                                'headache': ['headache'],
                                'allergic': ['allergic', 'allergy'],
                                'bleeding': ['bleeding'],
                                'liver': ['liver', 'enzyme'],
                                'confusion': ['confusion'],
                                'falls': ['fall', 'fell']
                            }
                            keywords = symptom_keywords.get(symptom, [symptom])
                            if any(kw in desc for kw in keywords):
                                key = (product, symptom)
                                symptom_product[key] = symptom_product.get(key, 0) + 1
                
                if symptom_product:
                    cross_patterns.append({
                        'type': 'symptom_product',
                        'patterns': {str(k): v for k, v in symptom_product.items()}
                    })
            
            analytics_results['cross_dimensional'] = cross_patterns
            
            # Statistical anomaly detection on monthly trends
            if analytics_results.get('temporal', {}).get('monthly_counts'):
                monthly_counts = analytics_results['temporal']['monthly_counts']
                anomalies = detect_statistical_anomalies(monthly_counts, threshold=2.5)
                if anomalies.get('anomalies'):
                    analytics_results['anomalies'] = anomalies
                    
                    # Format anomaly detection with root cause analysis
                    formatted_anomalies = format_anomaly_detection(
                        anomalies,
                        context_data=context.retrieved_data[:100] if context.retrieved_data else None
                    )
                    if formatted_anomalies.get('formatted'):
                        analytics_results['anomalies_formatted'] = formatted_anomalies
            
            # Calculate confidence score for insights
            statistical_sig = 1.0 - analytics_results.get('temporal', {}).get('p_value', 1.0) if analytics_results.get('temporal', {}).get('p_value') else 0.5
            pattern_strength = 0.8 if analytics_results.get('temporal', {}).get('trend') != 'stable' else 0.3
            novelty = 0.9 if analytics_results.get('emerging_trend') else 0.5
            evidence_quality = min(len(context.retrieved_data) / 50.0, 1.0)  # More data = better evidence
            
            confidence = calculate_confidence_score(
                statistical_sig,
                pattern_strength,
                novelty,
                evidence_quality
            )
            analytics_results['confidence_score'] = confidence
            
            # Categorize insight (returns dict with primary, secondary, tertiary)
            query_text = context.query or ""
            category_result = categorize_insight(query_text, analytics_results)
            category = category_result.get("primary", "General")
            analytics_results['category'] = category
            analytics_results['category_details'] = category_result  # Store full categorization
            
            # Update context
            updates = {
                "analytics_results": analytics_results
            }
            
            return AgentResult(
                agent_name=self.name,
                success=True,
                output=analytics_results,
                context_updates=updates,
                confidence=confidence
            )
            
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"AnalyticsAgent Error: {str(e)}")
            print(f"Error Details: {error_details[:500]}")  # Print first 500 chars
            return AgentResult(
                agent_name=self.name,
                success=False,
                output={},
                error=str(e),
                confidence=0.0
            )

