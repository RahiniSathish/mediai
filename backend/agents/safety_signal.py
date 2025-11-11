"""
Safety Signal Agent
Medical safety concern detection
"""
from backend.agents.base_agent import BaseAgent, AgentContext, AgentResult
import re
from collections import Counter

class SafetySignalAgent(BaseAgent):
    """
    Specifically looks for patterns that might indicate patient safety issues
    - Emerging safety signals
    - Drug interaction alerts
    - Unusual pattern detection
    - Risk assessment
    - Pharmacological profile correlation
    """
    
    def __init__(self):
        super().__init__("SafetySignalAgent")
        # Safety-related keywords
        self.safety_keywords = [
            'severe', 'serious', 'adverse', 'side effect', 'allergy', 'allergic',
            'reaction', 'overdose', 'interaction', 'contraindication', 'warning',
            'emergency', 'hospital', 'urgent', 'critical', 'dangerous'
        ]
        
        # Known adverse events
        self.adverse_events = [
            'dizziness', 'nausea', 'fatigue', 'headache', 'rash', 'itching',
            'bleeding', 'liver', 'kidney', 'heart', 'breathing', 'chest pain',
            'confusion', 'drowsiness', 'fall', 'fainting'
        ]
        
        # Known pharmacological profiles (pattern correlations)
        # Maps symptoms/patterns to known drug metabolism issues
        self.pharmacological_profiles = {
            'fatigue_elderly': {
                'pattern': 'fatigue in elderly patients',
                'correlation': 'matches known drug metabolism issues in elderly',
                'risk': 'medium',
                'action': 'may require dosage adjustment'
            },
            'dizziness_falls': {
                'pattern': 'dizziness with falls',
                'correlation': 'potential CNS side effect',
                'risk': 'high',
                'action': 'requires immediate review'
            },
            'liver_enzyme_spike': {
                'pattern': 'liver enzyme concerns',
                'correlation': 'possible hepatotoxicity',
                'risk': 'high',
                'action': 'requires liver function monitoring'
            },
            'renal_impairment': {
                'pattern': 'renal impairment with intensified side effects',
                'correlation': 'matches pharmacological profile',
                'risk': 'medium',
                'action': 'requires monitoring'
            },
            'drug_interaction_bleeding': {
                'pattern': 'bleeding with multiple medications',
                'correlation': 'potential drug interaction',
                'risk': 'high',
                'action': 'requires drug interaction review'
            }
        }
    
    async def execute(self, context: AgentContext) -> AgentResult:
        """Detect safety signals in retrieved data"""
        try:
            if not context.retrieved_data:
                return AgentResult(
                    agent_name=self.name,
                    success=False,
                    output={},
                    error="No data to analyze",
                    confidence=0.0
                )
            
            safety_signals = []
            descriptions = [item.get('description', '').lower() for item in context.retrieved_data]
            
            # 1. Detect safety keywords
            safety_keyword_matches = {}
            for keyword in self.safety_keywords:
                matches = [i for i, desc in enumerate(descriptions) if keyword in desc]
                if matches:
                    safety_keyword_matches[keyword] = len(matches)
            
            # 2. Detect adverse events
            adverse_event_matches = {}
            for event in self.adverse_events:
                matches = [i for i, desc in enumerate(descriptions) if event in desc]
                if matches:
                    adverse_event_matches[event] = len(matches)
            
            # 3. Emerging patterns (if analytics available)
            emerging_patterns = []
            pharmacological_correlations = []
            
            if context.analytics_results:
                temporal = context.analytics_results.get('temporal', {})
                geographic = context.analytics_results.get('geographic', {})
                symptoms = context.analytics_results.get('symptoms', {})
                demographic_patterns = context.analytics_results.get('demographic_patterns', {})
                cross_dimensional = context.analytics_results.get('cross_dimensional', [])
                
                # Check for temporal increases
                if temporal.get('trend') == 'increasing':
                    change = temporal.get('change', '')
                    if change:
                        emerging_patterns.append({
                            'type': 'temporal_increase',
                            'description': f"{change} increase detected",
                            'severity': 'medium',
                            'evidence': f"{temporal.get('total_cases', 0)} cases"
                        })
                
                # Check for temporal spikes (current vs historical)
                if temporal.get('temporal_spike'):
                    spike = temporal['temporal_spike']
                    emerging_patterns.append({
                        'type': 'temporal_spike',
                        'description': f"{spike['current_count']} cases this month vs {spike['historical_avg']:.1f} historically",
                        'severity': 'high',
                        'evidence': f"{spike['increase_factor']:.1f}x increase"
                    })
                
                # Check for symptom-demographic correlations
                if symptoms and demographic_patterns:
                    # Check for fatigue in elderly pattern
                    if 'fatigue' in symptoms and demographic_patterns.get('reporter_ratio'):
                        ratio = demographic_patterns['reporter_ratio']
                        if ratio.get('ratio', 0) > 3:  # 3x more frequent
                            profile = self.pharmacological_profiles.get('fatigue_elderly')
                            if profile:
                                pharmacological_correlations.append({
                                    'pattern': profile['pattern'],
                                    'correlation': profile['correlation'],
                                    'risk': profile['risk'],
                                    'action': profile['action'],
                                    'evidence': f"{ratio['top']} reports {ratio['ratio']:.1f}x more frequently"
                                })
                
                # Check for dizziness + falls pattern
                if symptoms:
                    if 'dizziness' in symptoms and 'falls' in symptoms:
                        profile = self.pharmacological_profiles.get('dizziness_falls')
                        if profile:
                            pharmacological_correlations.append({
                                'pattern': profile['pattern'],
                                'correlation': profile['correlation'],
                                'risk': profile['risk'],
                                'action': profile['action'],
                                'evidence': f"{symptoms.get('dizziness', 0)} dizziness cases, {symptoms.get('falls', 0)} fall cases"
                            })
                
                # Check for liver enzyme spike
                if 'liver' in symptoms and temporal.get('temporal_spike'):
                    profile = self.pharmacological_profiles.get('liver_enzyme_spike')
                    if profile:
                        spike = temporal['temporal_spike']
                        pharmacological_correlations.append({
                            'pattern': profile['pattern'],
                            'correlation': profile['correlation'],
                            'risk': profile['risk'],
                            'action': profile['action'],
                            'evidence': f"{spike['current_count']} cases this month vs {spike['historical_avg']:.1f} historically"
                        })
                
                # Check for drug interactions
                potential_interactions = context.analytics_results.get('potential_interactions', [])
                if potential_interactions:
                    for interaction in potential_interactions:
                        products = interaction.get('products', [])
                        if len(products) >= 2:
                            # Check if bleeding is mentioned
                            desc = interaction.get('description', '').lower()
                            if 'bleeding' in desc or 'blood' in desc:
                                profile = self.pharmacological_profiles.get('drug_interaction_bleeding')
                                if profile:
                                    pharmacological_correlations.append({
                                        'pattern': profile['pattern'],
                                        'correlation': profile['correlation'],
                                        'risk': profile['risk'],
                                        'action': profile['action'],
                                        'evidence': f"Products: {', '.join(products)}"
                                    })
                
                # Geographic clustering
                concentrations = geographic.get('concentrations', {})
                if concentrations:
                    for country, percentage in concentrations.items():
                        if percentage > 50:
                            emerging_patterns.append({
                                'type': 'geographic_cluster',
                                'description': f"High concentration ({percentage:.1f}%) in {country}",
                                'severity': 'medium',
                                'evidence': f"{country} represents {percentage:.1f}% of cases"
                            })
            
            # 4. Combine signals
            if safety_keyword_matches or adverse_event_matches or emerging_patterns or pharmacological_correlations:
                signal = {
                    'type': 'safety_concern',
                    'keywords_found': safety_keyword_matches,
                    'adverse_events': adverse_event_matches,
                    'emerging_patterns': emerging_patterns,
                    'pharmacological_correlations': pharmacological_correlations,
                    'total_cases': len(context.retrieved_data),
                    'severity': self._assess_severity(safety_keyword_matches, adverse_event_matches, emerging_patterns, pharmacological_correlations)
                }
                
                # Add summary correlation if available
                if pharmacological_correlations:
                    primary_correlation = pharmacological_correlations[0]
                    signal['correlation_summary'] = primary_correlation.get('correlation', '')
                    signal['recommended_action'] = primary_correlation.get('action', '')
                
                safety_signals.append(signal)
            
            # Update context
            updates = {
                "safety_signals": safety_signals
            }
            
            return AgentResult(
                agent_name=self.name,
                success=True,
                output={
                    "signals_detected": len(safety_signals),
                    "signals": safety_signals,
                    "summary": self._generate_summary(safety_signals)
                },
                context_updates=updates,
                confidence=0.75 if safety_signals else 0.5
            )
            
        except Exception as e:
            return AgentResult(
                agent_name=self.name,
                success=False,
                output={},
                error=str(e),
                confidence=0.0
            )
    
    def _assess_severity(self, keywords, events, patterns, correlations=None):
        """Assess overall severity"""
        correlations = correlations or []
        
        # High severity indicators
        if any('severe' in k or 'serious' in k or 'critical' in k for k in keywords.keys()):
            return 'high'
        
        # Check pharmacological correlations for high risk
        if correlations:
            for corr in correlations:
                if corr.get('risk') == 'high':
                    return 'high'
        
        # Check for temporal spikes
        if patterns:
            for pattern in patterns:
                if pattern.get('type') == 'temporal_spike':
                    return 'high'
        
        # Medium severity indicators
        if len(patterns) > 2 or len(events) > 3 or correlations:
            return 'medium'
        
        return 'low'
    
    def _generate_summary(self, signals):
        """Generate human-readable summary"""
        if not signals:
            return "No significant safety signals detected"
        
        signal = signals[0]
        summary_parts = []
        
        # Add pharmacological correlation if available
        if signal.get('pharmacological_correlations'):
            corr = signal['pharmacological_correlations'][0]
            summary_parts.append(f"Pattern detected: {corr.get('pattern', 'N/A')} - {corr.get('correlation', 'N/A')}")
        
        if signal.get('adverse_events'):
            events = list(signal['adverse_events'].keys())[:3]
            summary_parts.append(f"Adverse events: {', '.join(events)}")
        
        if signal.get('emerging_patterns'):
            summary_parts.append(f"{len(signal['emerging_patterns'])} emerging pattern(s) detected")
        
        return ". ".join(summary_parts) if summary_parts else "Safety signals detected"

