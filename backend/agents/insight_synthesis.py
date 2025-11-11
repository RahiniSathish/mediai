"""
Insight Synthesis Agent
Consolidates multi-agent results into coherent, actionable insights
"""
from backend.agents.base_agent import BaseAgent, AgentContext, AgentResult
from backend.config import config
from openai import OpenAI, AzureOpenAI
from datetime import datetime
import uuid
import json

class InsightSynthesisAgent(BaseAgent):
    """
    Takes findings from all other agents and combines them into coherent insights
    Example: Combines query understanding + data retrieval + analytics + safety signals
    into a single actionable insight card
    """
    
    def __init__(self):
        super().__init__("InsightSynthesisAgent")
        # Initialize LLM client
        if config.use_azure_openai:
            self.client = AzureOpenAI(
                api_key=config.AZURE_OPENAI_API_KEY,
                api_version=config.AZURE_OPENAI_API_VERSION,
                azure_endpoint=config.AZURE_OPENAI_ENDPOINT
            )
            self.deployment = config.AZURE_OPENAI_DEPLOYMENT_NAME
        elif config.use_openai:
            self.client = OpenAI(api_key=config.OPENAI_API_KEY)
            self.deployment = None
        else:
            self.client = None
            self.deployment = None
    
    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Synthesize all agent findings into final insight
        Addresses pain points:
        1. "Too many unspecific results" - Filters and validates before presenting
        2. "Highlighting basic FAQs as insights" - Requires multiple agent validation
        3. "Not able to combine different requests" - Works across entire dataset
        4. "Only doing it step by step" - Automates entire analysis
        """
        try:
            # Collect all findings
            findings = {
                "query": context.query,
                "intent": context.user_intent,
                "entities": context.entities,
                "data_retrieved": len(context.retrieved_data),
                "analytics": context.analytics_results,
                "safety_signals": context.safety_signals
            }
            
            # Filter out basic FAQs - requires multiple agents to agree
            if self._is_basic_faq(findings, context):
                return AgentResult(
                    agent_name=self.name,
                    success=True,
                    output={
                        "id": str(uuid.uuid4()),
                        "title": "No significant insights detected",
                        "category": "Operational",
                        "confidence_score": 0.3,
                        "confidence": "Low (0.30) - insufficient validation",
                        "summary": f"Found {findings['data_retrieved']} inquiries, but no significant patterns or safety signals detected. This may be a basic FAQ or requires more specific query.",
                        "key_findings": [
                            f"Total matches: {findings['data_retrieved']}",
                            "No significant patterns detected",
                            "Multiple agent validation required for insights"
                        ],
                        "recommended_actions": [
                            "Refine query with specific product, country, or symptom",
                            "Check if this is a frequently asked question"
                        ],
                        "created_at": datetime.now().isoformat(),
                        "status": "filtered_out",
                        # Always include evidence, impact, and priority even for filtered insights
                        "evidence": self._build_evidence(context),
                        "impact_assessment": self._assess_business_impact(findings, context),
                        "priority": self._calculate_priority(findings, context, 0.3)
                    },
                    context_updates={},
                    confidence=0.3
                )
            
            # Ensure multiple agents have validated
            if not self._requires_multiple_agent_validation(findings, context):
                return AgentResult(
                    agent_name=self.name,
                    success=True,
                    output={
                        "id": str(uuid.uuid4()),
                        "title": "Insufficient validation for insight",
                        "category": "Operational",
                        "confidence_score": 0.4,
                        "confidence": "Low (0.40) - single agent validation",
                        "summary": f"Found {findings['data_retrieved']} inquiries, but requires validation from multiple agents to generate actionable insight.",
                        "key_findings": [
                            f"Total matches: {findings['data_retrieved']}",
                            "Requires multiple agent validation",
                            "Single agent validation insufficient"
                        ],
                        "recommended_actions": [
                            "Query may need more specific parameters",
                            "Additional data or analysis may be needed"
                        ],
                        "created_at": datetime.now().isoformat(),
                        "status": "insufficient_validation",
                        # Always include evidence, impact, and priority
                        "evidence": self._build_evidence(context),
                        "impact_assessment": self._assess_business_impact(findings, context),
                        "priority": self._calculate_priority(findings, context, 0.4)
                    },
                    context_updates={},
                    confidence=0.4
                )
            
            # Generate insight using LLM if available
            if self.client:
                insight = await self._generate_with_llm(findings, context)
            else:
                insight = self._generate_fallback(findings, context)
            
            return AgentResult(
                agent_name=self.name,
                success=True,
                output=insight,
                context_updates={},
                confidence=insight.get('confidence_score', 0.7)
            )
            
        except Exception as e:
            # Fallback insight
            insight = self._generate_fallback({
                "query": context.query,
                "data_retrieved": len(context.retrieved_data)
            }, context)
            
            return AgentResult(
                agent_name=self.name,
                success=True,
                output=insight,
                confidence=0.6
            )
    
    async def _generate_with_llm(self, findings: dict, context: AgentContext) -> dict:
        """Generate insight using LLM"""
        prompt = f"""
You are an Insight Synthesis Agent. Combine findings from multiple AI agents into a coherent, actionable insight.

User Query: "{findings['query']}"
Intent: {findings['intent']}
Entities: {findings['entities']}

Data Retrieved: {findings['data_retrieved']} inquiries

Analytics Results:
{json.dumps(findings['analytics'], indent=2)}

Safety Signals:
{json.dumps(findings['safety_signals'], indent=2)}

Generate a comprehensive insight card with:
1. Title (one sentence, specific and actionable)
2. Category (Safety, Commercial, or Operational)
3. Summary (2-3 sentences explaining the finding)
4. Confidence score (0.0 to 1.0 based on evidence strength)
5. Key findings (3-5 bullet points)
6. Recommended actions (2-3 actionable items)
7. Evidence summary (brief stats)

Return JSON format:
{{
    "title": "...",
    "category": "Safety|Commercial|Operational",
    "summary": "...",
    "confidence_score": 0.0-1.0,
    "key_findings": ["...", "..."],
    "recommended_actions": ["...", "..."],
    "evidence_summary": "..."
}}
"""
        model = self.deployment if self.deployment else "gpt-4-turbo-preview"
        response = self.client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3
        )
        
        content = response.choices[0].message.content
        # Extract JSON
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        
        insight_data = json.loads(content)
        
        # Create full insight object with confidence format
        
        # Calculate confidence with validation details
        confidence_score = insight_data.get("confidence_score", 0.7)
        
        # Determine confidence level
        if confidence_score >= 0.8:
            confidence_level = "High"
        elif confidence_score >= 0.6:
            confidence_level = "Medium"
        else:
            confidence_level = "Low"
        
        # Build confidence description with validation info
        validation_details = []
        if findings.get('analytics'):
            validation_details.append("analytics")
        if findings.get('safety_signals'):
            validation_details.append("safety signals")
        if findings.get('analytics', {}).get('temporal', {}).get('trend'):
            validation_details.append("temporal analysis")
        
        # Multiple agent validation if 2+ agents involved
        agent_count = len([v for v in [findings.get('analytics'), findings.get('safety_signals')] if v])
        if agent_count >= 2:
            validation_details.append("multiple agent validation")
        
        if validation_details:
            confidence_description = f"{confidence_level} ({confidence_score:.2f}) - {', '.join(validation_details)}"
        else:
            confidence_description = f"{confidence_level} ({confidence_score:.2f})"
        
        return {
            "id": str(uuid.uuid4()),
            "title": insight_data.get("title", "Insight from analysis"),
            "category": insight_data.get("category", "Operational"),
            "category_details": context.analytics_results.get("category_details", {}),  # PRIMARY/SECONDARY/TERTIARY
            "confidence_score": confidence_score,
            "confidence": confidence_description,  # Human-readable format
            "summary": insight_data.get("summary", ""),
            "key_findings": insight_data.get("key_findings", []),
            "recommended_actions": self._enhance_llm_recommendations_with_geographic(
                insight_data.get("recommended_actions", []),
                findings,
                context
            ),
            "evidence_summary": insight_data.get("evidence_summary", ""),
            "supporting_cases": [item.get('id', str(i)) for i, item in enumerate(context.retrieved_data[:10])],
            "created_at": datetime.now().isoformat(),
            "status": "pending_review",
            "agents_involved": ["QueryUnderstanding", "DataRetrieval", "Analytics", "SafetySignal", "InsightSynthesis"],
            # Evidence-based validation
            "evidence": self._build_evidence(context),
            # Business impact assessment
            "impact_assessment": self._assess_business_impact(findings, context),
            # Insight prioritization
            "priority": self._calculate_priority(findings, context, confidence_score),
            # Insight categorization (already done via category)
            # Formatted analytics outputs (FR-021, FR-022, FR-023)
            "product_comparison_formatted": findings.get('analytics', {}).get('product_comparison_formatted'),
            "emerging_trend_formatted": findings.get('analytics', {}).get('emerging_trend'),
            "anomalies_formatted": findings.get('analytics', {}).get('anomalies_formatted'),
        }
    
    def _generate_fallback(self, findings: dict, context: AgentContext) -> dict:
        """Generate insight without LLM - Enhanced with analytics details"""
        # Determine category (use category_details if available from analytics)
        analytics = context.analytics_results or {}
        category_details = analytics.get('category_details', {})
        
        if category_details and category_details.get('primary'):
            category = category_details.get('primary', 'Operational')
        else:
            category = "Operational"
            if context.safety_signals:
                category = "Safety"
            elif context.user_intent and "commercial" in str(context.user_intent).lower():
                category = "Commercial"
        
        # Extract analytics details
        analytics = context.analytics_results or {}
        temporal = analytics.get('temporal', {})
        geographic = analytics.get('geographic', {})
        products = analytics.get('products', {})
        reporter_types = analytics.get('reporter_types', {})
        demographic_patterns = analytics.get('demographic_patterns', {})
        
        # Generate title based on findings
        title = f"Analysis results for: {findings['query']}"
        
        # Enhanced title generation (matching requirements example format)
        safety_signals_list = context.safety_signals if isinstance(context.safety_signals, list) else []
        products = analytics.get('products', {})
        primary_product = max(products.items(), key=lambda x: x[1])[0] if products else None
        
        if safety_signals_list and primary_product:
            signal = safety_signals_list[0]
            if signal.get('pharmacological_correlations'):
                # Match example: "CRITICAL INSIGHT: Emerging Safety Signal - Product X"
                title = f"Emerging Safety Signal - {primary_product}"
            else:
                title = f"Safety Signal Detected - {primary_product}"
        elif temporal.get('trend') == 'increasing':
            change = temporal.get('change', '')
            if change:
                title = f"Increasing trend detected: {change}"
            else:
                title = f"Increasing trend detected for {findings['query']}"
        elif temporal.get('trend') == 'decreasing':
            change = temporal.get('change', '')
            if change:
                title = f"Decreasing trend detected: {change}"
        elif safety_signals_list:
            title = f"Safety Signal Detected: {findings['query']}"
        else:
            title = f"Analysis results for: {findings['query']}"
        
        # Generate comprehensive summary (matching requirements example format)
        summary_parts = []
        
        # Extract key information for comprehensive summary
        safety_signals_list = context.safety_signals if isinstance(context.safety_signals, list) else []
        primary_product = None
        primary_country = None
        primary_symptom = None
        
        # Get primary product
        if products:
            primary_product = max(products.items(), key=lambda x: x[1])[0]
        
        # Get primary country
        if geographic.get('concentrations'):
            concentrations = geographic['concentrations']
            if concentrations:
                primary_country = max(concentrations.items(), key=lambda x: x[1])[0]
        
        # Get primary symptom
        symptoms = analytics.get('symptoms', {})
        if symptoms:
            primary_symptom = max(symptoms.items(), key=lambda x: x[1])[0]
        
        # Build summary matching requirements example
        if safety_signals_list and primary_product:
            signal = safety_signals_list[0]
            
            # Pattern description
            pattern_desc = []
            if temporal.get('change'):
                pattern_desc.append(f"{temporal['change']} increase")
            if primary_symptom:
                pattern_desc.append(f"{primary_symptom} reports")
            if primary_country:
                pattern_desc.append(f"in {primary_country}")
            
            pattern_str = ", ".join(pattern_desc) if pattern_desc else "pattern detected"
            
            # Add pharmacological correlation if available
            if signal.get('pharmacological_correlations'):
                corr = signal['pharmacological_correlations'][0]
                summary_parts.append(f"Pattern detected: {corr.get('pattern', pattern_str)} - {corr.get('correlation', '')}, requires monitoring.")
            else:
                summary_parts.append(f"Pattern detected: {pattern_str}.")
            
            # Add demographic info if available
            if demographic_patterns:
                demo = demographic_patterns.get('reporter_ratio', {})
                if demo:
                    summary_parts.append(f"Primarily {demo.get('top', 'patients')} ({demo.get('ratio', 0):.0f}x more frequent).")
        else:
            summary_parts.append(f"Found {findings['data_retrieved']} relevant inquiries matching your query.")
            
            # Add temporal insights
            if temporal.get('trend'):
                trend = temporal['trend']
                change = temporal.get('change', '')
                if change:
                    summary_parts.append(f"{trend.capitalize()} trend detected ({change}).")
                else:
                    summary_parts.append(f"{trend.capitalize()} trend detected.")
            
            # Add geographic insights
            if geographic.get('concentrations'):
                concentrations = geographic['concentrations']
                if concentrations:
                    top_country = max(concentrations.items(), key=lambda x: x[1])
                    summary_parts.append(f"Geographic concentration: {top_country[0]} ({top_country[1]:.1f}% of cases).")
        
        summary = " ".join(summary_parts)
        
        # Generate key findings (matching requirements example format)
        key_findings = []
        
        # Pattern description (matching example: "35% increase in fatigue reports in Germany")
        pattern_parts = []
        if temporal.get('change'):
            pattern_parts.append(temporal['change'])
        
        symptoms = analytics.get('symptoms', {})
        if symptoms:
            top_symptom = max(symptoms.items(), key=lambda x: x[1])
            pattern_parts.append(f"{top_symptom[0]} reports")
        
        if geographic.get('concentrations'):
            concentrations = geographic['concentrations']
            if concentrations:
                top_country = max(concentrations.items(), key=lambda x: x[1])
                pattern_parts.append(f"in {top_country[0]}")
        
        if pattern_parts:
            key_findings.append(f"Pattern: {' '.join(pattern_parts)}")
        
        # Product comparison insights (if available)
        product_comparison = analytics.get('product_comparison_formatted', {})
        if product_comparison.get('formatted'):
            key_findings.append(f"Product Comparison: {product_comparison.get('overall_insight', 'Differences detected between products')}")
            if product_comparison.get('strengths'):
                for strength in product_comparison['strengths'][:2]:  # Limit to 2
                    key_findings.append(f"  • {strength}")
        
        # Emerging trend alert (if available)
        emerging_trend = analytics.get('emerging_trend', {})
        if emerging_trend.get('emerging'):
            alert_text = f"🚨 EMERGING TREND: {emerging_trend.get('pattern', 'Pattern')} - "
            alert_text += f"{emerging_trend.get('growth_percentage', 0):.0f}% increase"
            if emerging_trend.get('novelty_description'):
                alert_text += f" ({emerging_trend['novelty_description']})"
            key_findings.insert(0, alert_text)  # Put at top
        
        # Statistical anomaly detection (if available)
        anomalies_formatted = analytics.get('anomalies_formatted', {})
        if anomalies_formatted.get('formatted') and anomalies_formatted.get('anomalies'):
            for anomaly_item in anomalies_formatted['anomalies'][:2]:  # Limit to 2
                anomaly_text = f"⚠️ ANOMALY: {anomaly_item.get('key', 'Period')} - "
                anomaly_text += f"{anomaly_item.get('value', 0):.0f} complaints "
                anomaly_text += f"(z-score: {anomaly_item.get('z_score', 0):.1f}, {anomaly_item.get('significance', 'Anomalous')})"
                key_findings.append(anomaly_text)
        
        # Demographic pattern (matching example: "primarily elderly patients")
        if demographic_patterns:
            demo = demographic_patterns.get('reporter_ratio', {})
            if demo:
                key_findings.append(f"Demographic: Primarily {demo.get('top', 'patients')} ({demo.get('ratio', 0):.0f}x more frequent)")
        
        # Evidence (matching example: "47 German inquiries in Q3 vs 12 in Q2")
        evidence_parts = []
        if temporal.get('temporal_spike'):
            spike = temporal['temporal_spike']
            if primary_country:
                evidence_parts.append(f"{spike['current_count']} {primary_country} inquiries")
            else:
                evidence_parts.append(f"{spike['current_count']} inquiries")
            evidence_parts.append(f"this month vs {spike['historical_avg']:.0f} historically")
        elif temporal.get('change') and primary_country:
            # Fallback: use total cases
            total = findings['data_retrieved']
            evidence_parts.append(f"{total} {primary_country} inquiries")
        
        if evidence_parts:
            key_findings.append(f"Evidence: {' '.join(evidence_parts)}")
        
        # Safety concern (matching example: "Matches known pharmacokinetic profile")
        safety_signals_list = context.safety_signals if isinstance(context.safety_signals, list) else []
        if safety_signals_list:
            signal = safety_signals_list[0]
            if signal.get('correlation_summary'):
                key_findings.append(f"Safety Concern: {signal['correlation_summary']}")
            elif signal.get('pharmacological_correlations'):
                corr = signal['pharmacological_correlations'][0]
                key_findings.append(f"Safety Concern: {corr.get('correlation', 'Safety pattern detected')}")
        
        # Business impact (if product identified)
        if primary_product and primary_country:
            key_findings.append(f"Business Impact: Affects {primary_country} market for {primary_product}")
        
        # Fallback: basic findings if no pattern detected
        if not key_findings:
            key_findings.append(f"Total matches: {findings['data_retrieved']}")
            if temporal.get('trend'):
                key_findings.append(f"Temporal trend: {temporal['trend']}")
            if context.analysis_type:
                key_findings.append(f"Analysis type: {context.analysis_type}")
        
        # Generate recommended actions with formatted geographic business impact
        recommended_actions = []
        geographic_recommendations = self._generate_geographic_business_recommendations(
            geographic, temporal, safety_signals_list if isinstance(context.safety_signals, list) else [],
            findings.get('data_retrieved', 0)
        )
        
        safety_signals_list = context.safety_signals if isinstance(context.safety_signals, list) else []
        
        # Primary action based on safety signal
        if safety_signals_list:
            signal = safety_signals_list[0]
            
            # Use recommended action from safety signal if available
            if signal.get('recommended_action'):
                recommended_actions.append(signal['recommended_action'])
            elif signal.get('pharmacological_correlations'):
                corr = signal['pharmacological_correlations'][0]
                action = corr.get('action', '')
                if action:
                    recommended_actions.append(action)
            
            # Add medical affairs review
            recommended_actions.append("Immediate review by medical affairs team")
        else:
            # Fallback actions
            if temporal.get('trend') == 'increasing':
                recommended_actions.append("Monitor trend closely for continued increase")
                recommended_actions.append("Review underlying causes of increase")
            
            if not recommended_actions:
                recommended_actions = [
                    "Review retrieved inquiries",
                    "Consider further analysis if needed"
                ]
        
        # Add formatted geographic recommendations
        if geographic_recommendations.get('country_specific'):
            recommended_actions.extend(geographic_recommendations['country_specific'])
        
        if geographic_recommendations.get('global'):
            recommended_actions.extend(geographic_recommendations['global'])
        
        # Add product comparison opportunities (if available)
        product_comparison = findings.get('analytics', {}).get('product_comparison_formatted', {})
        if product_comparison.get('formatted') and product_comparison.get('opportunities'):
            recommended_actions.extend(product_comparison['opportunities'][:3])  # Limit to 3
        
        # Add emerging trend recommendation (if available)
        emerging_trend = findings.get('analytics', {}).get('emerging_trend', {})
        if emerging_trend.get('emerging') and emerging_trend.get('recommendation'):
            recommended_actions.insert(0, f"🚨 URGENT: {emerging_trend['recommendation']}")
        
        # Add anomaly detection recommendations (if available)
        anomalies_formatted = findings.get('analytics', {}).get('anomalies_formatted', {})
        if anomalies_formatted.get('formatted') and anomalies_formatted.get('business_impact'):
            impact = anomalies_formatted['business_impact']
            recommended_actions.append(f"⚠️ Investigate anomaly: {impact.get('description', 'Potential issue detected')}")
        
        # Calculate confidence based on multiple factors
        confidence = 0.6
        
        # Base confidence on data volume
        if findings['data_retrieved'] > 50:
            confidence = 0.75
        elif findings['data_retrieved'] > 20:
            confidence = 0.7
        elif findings['data_retrieved'] > 10:
            confidence = 0.65
        
        # Increase confidence if temporal trend detected
        if temporal.get('trend'):
            confidence += 0.05
        
        # Increase confidence if safety signals detected
        safety_signals_list = context.safety_signals if isinstance(context.safety_signals, list) else []
        if safety_signals_list:
            confidence += 0.1
        
        # Increase confidence if pharmacological correlations found
        if safety_signals_list:
            signal = safety_signals_list[0]
            if signal.get('pharmacological_correlations'):
                confidence += 0.05
        
        # Increase confidence if multiple agents validated (analytics + safety)
        agent_count = 0
        if analytics:
            agent_count += 1
        if safety_signals_list:
            agent_count += 1
        if temporal.get('trend'):
            agent_count += 1
        
        # Multiple agent validation bonus
        if agent_count >= 2:
            confidence += 0.05
        
        # Cap confidence at 0.95
        confidence = min(confidence, 0.95)
        
        # Determine confidence level (High/Medium/Low)
        if confidence >= 0.8:
            confidence_level = "High"
        elif confidence >= 0.6:
            confidence_level = "Medium"
        else:
            confidence_level = "Low"
        
        # Build confidence description with validation info
        confidence_parts = [confidence_level, f"({confidence:.2f})"]
        
        # Add validation details
        validation_details = []
        if analytics:
            validation_details.append("analytics")
        if safety_signals_list:
            validation_details.append("safety signals")
        if temporal.get('trend'):
            validation_details.append("temporal analysis")
        if agent_count >= 2:
            validation_details.append("multiple agent validation")
        
        if validation_details:
            confidence_description = f"{confidence_level} ({confidence:.2f}) - {', '.join(validation_details)}"
        else:
            confidence_description = f"{confidence_level} ({confidence:.2f})"
        
        # Generate evidence summary
        evidence_parts = []
        evidence_parts.append(f"{findings['data_retrieved']} inquiries analyzed")
        
        if temporal.get('trend'):
            evidence_parts.append(f"{temporal['trend']} trend")
        
        if geographic.get('concentrations'):
            evidence_parts.append(f"{len(geographic['concentrations'])} geographic concentration(s)")
        
        if context.safety_signals:
            signals = context.safety_signals if isinstance(context.safety_signals, list) else []
            if signals:
                evidence_parts.append(f"{len(signals)} safety signal(s)")
        
        evidence_summary = ", ".join(evidence_parts)
        
        # Build evidence first
        evidence = self._build_evidence(context)
        
        # Add citation markers to summary
        if evidence.get("citations"):
            from backend.services.evidence_service import format_evidence_with_citations
            summary_with_citations = format_evidence_with_citations(summary, evidence)
        else:
            summary_with_citations = summary
        
        return {
            "id": str(uuid.uuid4()),
            "title": title,
            "category": category,
            "category_details": category_details,  # PRIMARY/SECONDARY/TERTIARY
            "confidence_score": confidence,
            "confidence": confidence_description,  # Human-readable format
            "summary": summary_with_citations,  # Summary with citation markers
            "key_findings": key_findings,
            "recommended_actions": recommended_actions,
            "evidence_summary": evidence_summary,
            "supporting_cases": [item.get('id', str(i)) for i, item in enumerate(context.retrieved_data[:10])],
            "created_at": datetime.now().isoformat(),
            "status": "pending_review",
            "agents_involved": ["QueryUnderstanding", "DataRetrieval", "Analytics", "SafetySignal" if context.safety_signals else None, "InsightSynthesis"],
            # Evidence-based validation
            "evidence": evidence,
            # Business impact assessment
            "impact_assessment": self._assess_business_impact(findings, context),
            # Insight prioritization
            "priority": self._calculate_priority(findings, context, confidence),
            # Insight categorization (already done via category)
            # Formatted analytics outputs (FR-021, FR-022, FR-023)
            "product_comparison_formatted": findings.get('analytics', {}).get('product_comparison_formatted'),
            "emerging_trend_formatted": findings.get('analytics', {}).get('emerging_trend'),
            "anomalies_formatted": findings.get('analytics', {}).get('anomalies_formatted'),
        }
    
    def _calculate_deadline(self, priority_score: float, priority_level: str) -> str:
        """
        Calculate deadline based on priority level
        """
        if priority_level == "URGENT":
            return "48 hours"
        elif priority_level == "HIGH":
            return "1 week"
        elif priority_level == "MEDIUM":
            return "1 month"
        elif priority_level == "LOW-MEDIUM":
            return "2 months"
        else:
            return "Quarterly review"
    
    def _get_action_required(self, priority_level: str, impact_assessment: dict) -> str:
        """
        Get action required based on priority level and impact
        """
        if priority_level == "URGENT":
            if impact_assessment.get("safety_impact", 0) > 7.0:
                return "Immediate medical review required"
            elif impact_assessment.get("regulatory_risk", 0) > 7.0:
                return "Regulatory review required"
            else:
                return "Immediate action required"
        elif priority_level == "HIGH":
            if impact_assessment.get("commercial_impact", 0) > 6.0:
                return "Market-specific task force"
            else:
                return "Task force review"
        elif priority_level == "MEDIUM":
            return "Materials review and update"
        elif priority_level == "LOW-MEDIUM":
            return "Process improvement review"
        else:
            return "Track for planning purposes"
    
    def _is_basic_faq(self, findings: dict, context: AgentContext) -> bool:
        """
        Filter out basic FAQs - requires significant patterns or safety signals
        Addresses pain point: "Highlighting basic FAQs as insights"
        """
        # If no data retrieved, likely a FAQ
        if findings['data_retrieved'] == 0:
            return True
        
        # If very few results (< 5), likely a FAQ
        if findings['data_retrieved'] < 5:
            return True
        
        # Check if there are significant patterns
        analytics = findings.get('analytics', {})
        safety_signals = findings.get('safety_signals', [])
        
        # If no analytics patterns AND no safety signals, likely a FAQ
        has_patterns = (
            analytics.get('temporal', {}).get('trend') or
            analytics.get('geographic', {}).get('concentrations') or
            analytics.get('symptoms') or
            analytics.get('demographic_patterns')
        )
        
        has_safety_signals = (
            isinstance(safety_signals, list) and len(safety_signals) > 0
        )
        
        # If no patterns and no safety signals, filter out as FAQ
        if not has_patterns and not has_safety_signals:
            return True
        
        return False
    
    def _requires_multiple_agent_validation(self, findings: dict, context: AgentContext) -> bool:
        """
        Ensure multiple agents have validated before presenting insight
        Addresses pain point: "Multiple agents must agree something is truly insightful"
        """
        # Count agent validations
        agent_validations = 0
        
        # Analytics Agent validation
        analytics = findings.get('analytics', {})
        if analytics:
            # Check if analytics found meaningful patterns
            if (
                analytics.get('temporal', {}).get('trend') or
                analytics.get('geographic', {}).get('concentrations') or
                analytics.get('symptoms') or
                analytics.get('demographic_patterns') or
                analytics.get('cross_dimensional')
            ):
                agent_validations += 1
        
        # Safety Signal Agent validation
        safety_signals = findings.get('safety_signals', [])
        if isinstance(safety_signals, list) and len(safety_signals) > 0:
            agent_validations += 1
        
        # Data Retrieval Agent validation (if significant data retrieved)
        if findings['data_retrieved'] >= 10:
            agent_validations += 1
        
        # Require at least 2 agent validations for actionable insight
        return agent_validations >= 2
    
    def _build_evidence(self, context: AgentContext) -> dict:
        """
        Evidence-based validation
        Build comprehensive evidence structure with supporting cases
        Includes categorized citations (direct mentions, similar cases, statistical support)
        """
        from backend.services.evidence_service import categorize_evidence_citations, build_evidence_display
        
        # Categorize evidence
        categorized = categorize_evidence_citations(context.retrieved_data, context.query)
        
        # Build evidence structure
        evidence = {
            "supporting_cases": [],
            "total_supporting_cases": len(context.retrieved_data),
            "evidence_quality_score": 0.0,
            "direct_mentions": categorized.get("direct_mentions", []),
            "similar_cases": categorized.get("similar_cases", []),
            "citations": categorized.get("citations", []),
            "evidence_display": build_evidence_display(categorized)
        }
        
        # Extract top supporting cases with excerpts (for backward compatibility)
        for i, case in enumerate(context.retrieved_data[:10]):
            evidence["supporting_cases"].append({
                "case_id": case.get('id', f"case_{i}"),
                "description_excerpt": case.get('description', '')[:200],
                "metadata": case.get('metadata', {}),
                "relevance_score": case.get('hybrid_score', 0.0)
            })
        
        # Calculate evidence quality score
        quality_factors = []
        
        # Factor 1: Number of cases (more = better, up to 50)
        case_count = len(context.retrieved_data)
        case_score = min(case_count / 50.0, 1.0)
        quality_factors.append(case_score * 0.4)
        
        # Factor 2: Average relevance score
        if context.retrieved_data:
            avg_relevance = sum(c.get('hybrid_score', 0.0) for c in context.retrieved_data[:10]) / min(len(context.retrieved_data), 10)
            quality_factors.append(avg_relevance * 0.3)
        else:
            quality_factors.append(0.0)
        
        # Factor 3: Temporal recency (if available)
        recent_cases = sum(1 for c in context.retrieved_data[:10] if c.get('temporal_boost', 1.0) > 1.0)
        recency_score = min(recent_cases / 5.0, 1.0)
        quality_factors.append(recency_score * 0.3)
        
        evidence["evidence_quality_score"] = sum(quality_factors)
        
        return evidence
    
    def _assess_business_impact(self, findings: dict, context: AgentContext) -> dict:
        """
        Business impact assessment
        Quantify impact: financial, regulatory, operational, strategic (0-10 scale)
        """
        impact = {
            "safety_impact": 0.0,
            "commercial_impact": 0.0,
            "operational_impact": 0.0,
            "regulatory_risk": 0.0,
            "strategic_impact": 0.0,
            "overall_impact_score": 0.0
        }
        
        analytics = findings.get('analytics', {})
        safety_signals = findings.get('safety_signals', [])
        temporal = analytics.get('temporal', {})
        geographic = analytics.get('geographic', {})
        
        # Safety Impact (0-10)
        if isinstance(safety_signals, list) and len(safety_signals) > 0:
            # High severity signals = high impact
            high_severity_count = sum(1 for s in safety_signals if s.get('severity') == 'high')
            medium_severity_count = sum(1 for s in safety_signals if s.get('severity') == 'medium')
            
            if high_severity_count > 0:
                impact["safety_impact"] = min(8.0 + (high_severity_count * 0.5), 10.0)
            elif medium_severity_count > 0:
                impact["safety_impact"] = min(5.0 + (medium_severity_count * 0.5), 8.0)
            else:
                impact["safety_impact"] = 3.0
        
        # Temporal spikes increase safety impact
        if temporal.get('temporal_spike'):
            spike = temporal['temporal_spike']
            if spike.get('increase_factor', 0) > 3.0:  # 3x increase
                impact["safety_impact"] = min(impact["safety_impact"] + 2.0, 10.0)
        
        # Regulatory Risk (0-10)
        # Safety signals + temporal spikes = regulatory concern
        if impact["safety_impact"] > 5.0:
            impact["regulatory_risk"] = impact["safety_impact"] * 0.8  # 80% of safety impact
        
        # Commercial Impact (0-10)
        # Geographic concentrations in key markets
        if geographic.get('concentrations'):
            concentrations = geographic['concentrations']
            # Key markets: Germany, Spain, France, UK
            key_markets = ['germany', 'spain', 'france', 'united kingdom', 'uk']
            for country, percentage in concentrations.items():
                if country.lower() in key_markets and percentage > 30:
                    impact["commercial_impact"] = min(impact["commercial_impact"] + (percentage / 10), 8.0)
        
        # Operational Impact (0-10)
        # Based on volume and trend
        data_volume = findings.get('data_retrieved', 0)
        if data_volume > 50:
            impact["operational_impact"] = min(data_volume / 10, 7.0)
        
        if temporal.get('trend') == 'increasing':
            impact["operational_impact"] = min(impact["operational_impact"] + 2.0, 10.0)
        
        # Strategic Impact (0-10)
        # Combination of all factors
        impact["strategic_impact"] = (
            impact["safety_impact"] * 0.3 +
            impact["commercial_impact"] * 0.25 +
            impact["regulatory_risk"] * 0.25 +
            impact["operational_impact"] * 0.2
        )
        
        # Overall Impact Score (weighted average)
        impact["overall_impact_score"] = (
            impact["safety_impact"] * 0.35 +
            impact["commercial_impact"] * 0.20 +
            impact["regulatory_risk"] * 0.25 +
            impact["operational_impact"] * 0.10 +
            impact["strategic_impact"] * 0.10
        )
        
        # Convert to human-readable levels
        def score_to_level(score):
            if score >= 8.0:
                return "High"
            elif score >= 5.0:
                return "Medium-High"
            elif score >= 3.0:
                return "Medium"
            elif score >= 1.0:
                return "Low-Medium"
            else:
                return "Low"
        
        impact["safety_impact_level"] = score_to_level(impact["safety_impact"])
        impact["commercial_impact_level"] = score_to_level(impact["commercial_impact"])
        impact["regulatory_risk_level"] = score_to_level(impact["regulatory_risk"])
        impact["operational_impact_level"] = score_to_level(impact["operational_impact"])
        impact["overall_impact_level"] = score_to_level(impact["overall_impact_score"])
        
        return impact
    
    def _generate_geographic_business_recommendations(
        self, 
        geographic: dict, 
        temporal: dict, 
        safety_signals: list,
        data_volume: int
    ) -> dict:
        """
        Generate formatted geographic business impact recommendations
        
        Matches requirements format:
        - "SPAIN URGENT: Localized educational materials needed"
        - "GERMANY: Current materials effective, maintain approach"
        - "GLOBAL: Consider Spanish findings for other metric-system markets"
        
        Returns:
        {
            "country_specific": ["SPAIN URGENT: ...", "GERMANY: ..."],
            "global": ["GLOBAL: ..."]
        }
        """
        country_recommendations = []
        global_recommendations = []
        
        if not geographic or not geographic.get('baseline_comparison'):
            return {
                "country_specific": [],
                "global": []
            }
        
        baseline_comparison = geographic.get('baseline_comparison', {})
        concentrations = geographic.get('concentrations', {})
        distribution = geographic.get('distribution', {})
        
        # Key markets for priority
        key_markets = ['germany', 'spain', 'france', 'united kingdom', 'uk']
        
        # Determine urgency based on multiple factors
        def calculate_urgency(country: str, percentage: float, comparison_data: dict) -> str:
            """Calculate urgency level: URGENT, HIGH, MEDIUM, LOW, or None"""
            urgency_score = 0
            
            # Factor 1: Concentration percentage
            if percentage >= 50:
                urgency_score += 3  # Very high concentration
            elif percentage >= 30:
                urgency_score += 2  # High concentration
            elif percentage >= 20:
                urgency_score += 1  # Moderate concentration
            
            # Factor 2: Baseline comparison (over-representation)
            if comparison_data:
                ratio = comparison_data.get('concentration_ratio', 1.0)
                if ratio >= 3.0:  # 300%+ above average
                    urgency_score += 3
                elif ratio >= 2.0:  # 200%+ above average
                    urgency_score += 2
                elif ratio >= 1.5:  # 150%+ above average
                    urgency_score += 1
            
            # Factor 3: Key market priority
            if country.lower() in key_markets:
                urgency_score += 1
            
            # Factor 4: Temporal trend
            if temporal.get('trend') == 'increasing':
                urgency_score += 1
            if temporal.get('temporal_spike'):
                urgency_score += 2
            
            # Factor 5: Safety signals
            if safety_signals:
                urgency_score += 2
            
            # Factor 6: Data volume
            if data_volume > 50:
                urgency_score += 1
            
            # Map to urgency level
            if urgency_score >= 7:
                return "URGENT"
            elif urgency_score >= 5:
                return "HIGH"
            elif urgency_score >= 3:
                return "MEDIUM"
            elif urgency_score >= 1:
                return "LOW"
            else:
                return None
        
        # Generate country-specific recommendations
        processed_countries = set()
        
        # Process countries with high concentrations first
        sorted_countries = sorted(
            concentrations.items(), 
            key=lambda x: x[1], 
            reverse=True
        )
        
        for country, percentage in sorted_countries:
            if country.lower() in processed_countries:
                continue
            
            comparison_data = baseline_comparison.get(country, {})
            urgency = calculate_urgency(country, percentage, comparison_data)
            
            # Determine recommendation based on pattern
            if percentage >= 50 or (comparison_data.get('concentration_ratio', 0) >= 2.5):
                # High concentration - needs action
                if urgency == "URGENT":
                    recommendation = f"{country.upper()} URGENT: Localized educational materials needed"
                elif urgency == "HIGH":
                    recommendation = f"{country.upper()} HIGH: Review and update localized materials"
                else:
                    recommendation = f"{country.upper()}: Investigate localized issue patterns"
            elif percentage < 10 and comparison_data.get('concentration_ratio', 1.0) < 0.7:
                # Low concentration - current approach working
                recommendation = f"{country.upper()}: Current materials effective, maintain approach"
            elif percentage >= 20:
                # Moderate concentration
                if urgency:
                    recommendation = f"{country.upper()} {urgency}: Monitor and consider localized adjustments"
                else:
                    recommendation = f"{country.upper()}: Monitor geographic pattern"
            else:
                # Low concentration, no action needed
                continue
            
            country_recommendations.append(recommendation)
            processed_countries.add(country.lower())
        
        # Generate GLOBAL recommendations
        # Check if pattern is significant enough for global consideration
        has_high_concentration = any(p >= 30 for p in concentrations.values())
        has_significant_spike = temporal.get('temporal_spike', {}).get('increase_factor', 0) >= 2.0
        has_multiple_hotspots = len([p for p in concentrations.values() if p >= 20]) >= 2
        
        if has_high_concentration or has_significant_spike:
            # Find top country with high concentration
            top_country = None
            top_percentage = 0
            for country, percentage in concentrations.items():
                if percentage > top_percentage and percentage >= 30:
                    top_country = country
                    top_percentage = percentage
            
            if top_country:
                # Determine global recommendation type
                comparison_data = baseline_comparison.get(top_country, {})
                ratio = comparison_data.get('concentration_ratio', 1.0)
                
                if ratio >= 2.5:
                    # Significant over-representation - consider for similar markets
                    global_recommendations.append(
                        f"GLOBAL: Consider {top_country} findings for other markets with similar characteristics"
                    )
                elif has_multiple_hotspots:
                    # Multiple hotspots - cross-market pattern
                    global_recommendations.append(
                        "GLOBAL: Cross-market pattern detected, review global strategy"
                    )
                elif temporal.get('trend') == 'increasing':
                    # Increasing trend - proactive global review
                    global_recommendations.append(
                        f"GLOBAL: Monitor trend globally, {top_country} may indicate emerging pattern"
                    )
        
        # Add general global recommendation if significant pattern
        if not global_recommendations and (has_high_concentration or has_significant_spike):
            global_recommendations.append(
                "GLOBAL: Review findings for applicability to other markets"
            )
        
        return {
            "country_specific": country_recommendations,
            "global": global_recommendations
        }
    
    def _enhance_llm_recommendations_with_geographic(
        self,
        llm_recommendations: list,
        findings: dict,
        context: AgentContext
    ) -> list:
        """
        Enhance LLM-generated recommendations with formatted geographic business impact recommendations
        """
        geographic = findings.get('analytics', {}).get('geographic', {})
        temporal = findings.get('analytics', {}).get('temporal', {})
        safety_signals = context.safety_signals if isinstance(context.safety_signals, list) else []
        data_volume = findings.get('data_retrieved', 0)
        
        geographic_recommendations = self._generate_geographic_business_recommendations(
            geographic, temporal, safety_signals, data_volume
        )
        
        # Combine LLM recommendations with geographic recommendations
        enhanced = list(llm_recommendations)
        
        if geographic_recommendations.get('country_specific'):
            enhanced.extend(geographic_recommendations['country_specific'])
        
        if geographic_recommendations.get('global'):
            enhanced.extend(geographic_recommendations['global'])
        
        return enhanced
    
    def _calculate_priority(self, findings: dict, context: AgentContext, confidence: float) -> dict:
        """
        Insight prioritization
        Priority = (Urgency*0.35) + (Impact*0.30) + (Confidence*0.20) + (Effort*0.15)
        """
        impact_assessment = self._assess_business_impact(findings, context)
        
        # Urgency (0-10): Based on safety signals, temporal spikes, regulatory risk
        urgency = 0.0
        
        safety_signals = findings.get('safety_signals', [])
        if isinstance(safety_signals, list) and len(safety_signals) > 0:
            high_severity = sum(1 for s in safety_signals if s.get('severity') == 'high')
            if high_severity > 0:
                urgency = min(8.0 + (high_severity * 0.5), 10.0)
            else:
                urgency = 5.0
        
        # Temporal spikes increase urgency
        temporal = findings.get('analytics', {}).get('temporal', {})
        if temporal.get('temporal_spike'):
            spike = temporal['temporal_spike']
            if spike.get('increase_factor', 0) > 2.0:
                urgency = min(urgency + 2.0, 10.0)
        
        # Regulatory risk increases urgency
        urgency = max(urgency, impact_assessment["regulatory_risk"] * 0.8)
        
        # Impact (0-10): Use overall impact score
        impact_score = impact_assessment["overall_impact_score"]
        
        # Confidence (0-10): Convert from 0-1 scale
        confidence_score = confidence * 10.0
        
        # Effort (0-10): Inverse - lower effort = higher score
        # More data = more effort to investigate
        data_volume = findings.get('data_retrieved', 0)
        if data_volume > 100:
            effort_score = 3.0  # High effort
        elif data_volume > 50:
            effort_score = 5.0  # Medium effort
        elif data_volume > 20:
            effort_score = 7.0  # Low-medium effort
        else:
            effort_score = 9.0  # Low effort
        
        # Calculate priority score
        priority_score = (
            urgency * 0.35 +
            impact_score * 0.30 +
            confidence_score * 0.20 +
            effort_score * 0.15
        )
        
        # Convert to priority level (matching requirements format)
        if priority_score >= 8.0:
            priority_level = "URGENT"
        elif priority_score >= 6.5:
            priority_level = "HIGH"
        elif priority_score >= 5.0:
            priority_level = "MEDIUM"
        elif priority_score >= 3.0:
            priority_level = "LOW-MEDIUM"
        else:
            priority_level = "MONITOR"
        
        return {
            "priority_score": float(priority_score),
            "priority_level": priority_level,
            "components": {
                "urgency": float(urgency),
                "impact": float(impact_score),
                "confidence": float(confidence_score),
                "effort": float(effort_score)
            },
            "formula": "Priority = (Urgency*0.35) + (Impact*0.30) + (Confidence*0.20) + (Effort*0.15)",
            "deadline": self._calculate_deadline(priority_score, priority_level),
            "action_required": self._get_action_required(priority_level, impact_assessment)
        }

