"""
Query Understanding Agent
Converts natural language to analytical intent
"""
from backend.agents.base_agent import BaseAgent, AgentContext, AgentResult
from backend.config import config
from openai import OpenAI, AzureOpenAI

class QueryUnderstandingAgent(BaseAgent):
    """
    Converts natural language queries into structured analytical requests
    Example: "Show me emerging side effect patterns for Tramadol in Germany"
    → {
        "intent": "safety_patterns",
        "entities": {"product": "Tramadol", "country": "Germany"},
        "filters": {"trade_name": "Tramadol", "country": "Germany"},
        "analysis_type": "emerging_trends"
    }
    """
    
    def __init__(self):
        super().__init__("QueryUnderstandingAgent")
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
        """Parse user query and extract intent, entities, filters"""
        try:
            if self.client:
                # Use LLM for sophisticated understanding
                prompt = f"""
Parse this medical inquiry query and extract structured information:

Query: "{context.query}"

Extract:
1. Intent: What does the user want? (safety_patterns, trend_analysis, comparison, simple_search, etc.)
2. Entities: Products, countries, symptoms, demographics mentioned
3. Filters: Structured filters for data retrieval
4. Analysis Type: What kind of analysis is needed? (emerging_trends, temporal_analysis, geographic_patterns, demographic_analysis, cross_product_comparison, time_series_complaints, etc.)

For packaging/complaint queries, use intent: "trend_analysis" or "commercial_analysis"
For comparison queries, use intent: "comparison" or "comparative_analysis"
For "what should we worry about", use intent: "safety_patterns" or "emerging_trends"

Return JSON format:
{{
    "intent": "trend_analysis",
    "primary_intent": "trend_analysis",
    "entities": {{
        "products": ["Tramadol"],
        "countries": ["Spain"],
        "geographies": ["Spain"],
        "symptoms": [],
        "demographics": [],
        "concepts": ["packaging", "complaints"]
    }},
    "filters": {{
        "trade_name": "Tramadol",
        "country": "Spain"
    }},
    "analysis_type": "time_series_complaints",
    "analytical_type": "time_series_complaints",
    "confidence": 0.92
}}
"""
                model = self.deployment if self.deployment else "gpt-4-turbo-preview"
                response = self.client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.1
                )
                
                import json
                content = response.choices[0].message.content
                # Extract JSON from response
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()
                
                parsed = json.loads(content)
            else:
                # Fallback: Simple keyword-based parsing
                parsed = self._simple_parse(context.query)
            
            # Update context
            updates = {
                "user_intent": parsed.get("intent", "general_search"),
                "entities": parsed.get("entities", {}),
                "filters": parsed.get("filters", {}),
                "analysis_type": parsed.get("analysis_type", "general")
            }
            
            # Ensure parsed includes all required fields
            if "primary_intent" not in parsed:
                parsed["primary_intent"] = parsed.get("intent", "general_search")
            if "analytical_type" not in parsed:
                parsed["analytical_type"] = parsed.get("analysis_type", "general")
            if "geographies" not in parsed.get("entities", {}):
                if "countries" in parsed.get("entities", {}):
                    parsed["entities"]["geographies"] = parsed["entities"]["countries"]
            
            # Extract timeframe if not present (post-processing)
            if "timeframe" not in parsed or parsed.get("timeframe") is None:
                query_lower = context.query.lower()
                if "last quarter" in query_lower or "previous quarter" in query_lower:
                    from datetime import datetime
                    today = datetime.now()
                    current_quarter = (today.month - 1) // 3
                    last_quarter = (current_quarter - 1) % 4
                    year = today.year if current_quarter > 0 else today.year - 1
                    start_month = last_quarter * 3 + 1
                    end_month = start_month + 2
                    last_day = 31 if end_month in [1, 3, 5, 7, 8, 10, 12] else 30 if end_month != 2 else 28
                    parsed["timeframe"] = {
                        "start": f"{year}-{start_month:02d}-01",
                        "end": f"{year}-{end_month:02d}-{last_day:02d}"
                    }
                    if "filters" not in parsed:
                        parsed["filters"] = {}
                    parsed["filters"]["time_period"] = "last quarter"
            
            return AgentResult(
                agent_name=self.name,
                success=True,
                output=parsed,
                context_updates=updates,
                confidence=parsed.get("confidence", 0.9)
            )
            
        except Exception as e:
            # Fallback to simple parsing
            parsed = self._simple_parse(context.query)
            
            # Ensure parsed includes all required fields
            if "primary_intent" not in parsed:
                parsed["primary_intent"] = parsed.get("intent", "general_search")
            if "analytical_type" not in parsed:
                parsed["analytical_type"] = parsed.get("analysis_type", "general")
            if "geographies" not in parsed.get("entities", {}):
                if "countries" in parsed.get("entities", {}):
                    parsed["entities"]["geographies"] = parsed["entities"]["countries"]
            
            return AgentResult(
                agent_name=self.name,
                success=True,
                output=parsed,
                context_updates={
                    "user_intent": parsed.get("intent", "general_search"),
                    "entities": parsed.get("entities", {}),
                    "filters": parsed.get("filters", {}),
                    "analysis_type": parsed.get("analysis_type", "general")
                },
                confidence=parsed.get("confidence", 0.6)
            )
    
    def _simple_parse(self, query: str) -> dict:
        """Simple keyword-based parsing fallback"""
        query_lower = query.lower()
        
        # Detect intent with better categorization
        intent = "general_search"
        primary_intent = "general_search"
        
        if any(word in query_lower for word in ["safety", "side effect", "adverse", "concern", "risk", "worry"]):
            intent = "safety_patterns"
            primary_intent = "safety_patterns"
        elif any(word in query_lower for word in ["packaging", "complaint", "complaints"]):
            intent = "trend_analysis"
            primary_intent = "trend_analysis"
        elif any(word in query_lower for word in ["trend", "increasing", "decreasing", "pattern", "over time"]):
            intent = "trend_analysis"
            primary_intent = "trend_analysis"
        elif any(word in query_lower for word in ["compare", "versus", "vs", "between"]):
            intent = "comparison"
            primary_intent = "comparative_analysis"
        
        # Extract entities (simple)
        entities = {}
        filters = {}
        concepts = []
        
        # Common product names (could be expanded)
        products = ["tramadol", "product x", "product y", "product z"]
        found_products = []
        for product in products:
            if product in query_lower:
                found_products.append(product.title())
                filters["trade_name"] = product.title()
        
        # Handle "all pain products" or "our pain products"
        if "all pain products" in query_lower or "our pain products" in query_lower:
            found_products = ["all pain products"]
            entities["products"] = ["all pain products"]
        
        if found_products:
            entities["products"] = found_products
        
        # Countries (expanded list)
        countries = ["germany", "spain", "france", "italy", "brazil", "mexico", "portugal", "uk", "united kingdom"]
        found_countries = []
        for country in countries:
            if country in query_lower:
                found_countries.append(country.title())
        
        # Set filters - prioritize single country
        if len(found_countries) == 1:
            filters["country"] = found_countries[0]
            entities["countries"] = found_countries
            entities["geographies"] = found_countries
        elif len(found_countries) > 1:
            filters["countries"] = found_countries
            entities["countries"] = found_countries
            entities["geographies"] = found_countries
        
        # Extract concepts
        if "packaging" in query_lower:
            concepts.append("packaging")
        if "complaint" in query_lower or "complaints" in query_lower:
            concepts.append("complaints")
        if "side effect" in query_lower or "side effects" in query_lower:
            concepts.append("side effects")
        if "comparison" in query_lower or "compare" in query_lower:
            concepts.append("comparison")
        
        if concepts:
            entities["concepts"] = concepts
        
        # Demographics
        demographics = []
        if "elderly" in query_lower:
            demographics.append("elderly patients")
        if demographics:
            entities["demographics"] = demographics
        
        # Also check for symptom mentions
        symptoms = ["fatigue", "dizziness", "nausea", "headache", "stomach", "allergic"]
        found_symptoms = []
        for symptom in symptoms:
            if symptom in query_lower:
                found_symptoms.append(symptom)
                filters["symptom"] = symptom
                break
        
        if found_symptoms:
            if "symptoms" not in entities:
                entities["symptoms"] = []
            entities["symptoms"].extend(found_symptoms)
        
        # Analysis type with better mapping
        analysis_type = "general"
        analytical_type = "general"
        
        if "packaging" in query_lower and "complaint" in query_lower:
            analysis_type = "temporal_analysis"
            analytical_type = "time_series_complaints"
        elif "compare" in query_lower or "comparison" in query_lower:
            analysis_type = "comparison"
            analytical_type = "cross_product_comparison"
        elif "emerging" in query_lower or "new" in query_lower:
            analysis_type = "emerging_trends"
            analytical_type = "emerging_trends"
        elif "trend" in query_lower or "over time" in query_lower:
            analysis_type = "temporal_analysis"
            analytical_type = "temporal_analysis"
        
        # Handle timeframes
        timeframe = None
        if "last quarter" in query_lower or "previous quarter" in query_lower:
            from datetime import datetime, timedelta
            today = datetime.now()
            current_quarter = (today.month - 1) // 3
            last_quarter = (current_quarter - 1) % 4
            year = today.year if current_quarter > 0 else today.year - 1
            start_month = last_quarter * 3 + 1
            end_month = start_month + 2
            last_day = 31 if end_month in [1, 3, 5, 7, 8, 10, 12] else 30 if end_month != 2 else 28
            timeframe = {
                "start": f"{year}-{start_month:02d}-01",
                "end": f"{year}-{end_month:02d}-{last_day:02d}"
            }
            filters["time_period"] = "last quarter"
        
        return {
            "intent": intent,
            "primary_intent": primary_intent,
            "entities": entities,
            "filters": filters,
            "analysis_type": analysis_type,
            "analytical_type": analytical_type,
            "timeframe": timeframe,
            "confidence": 0.85 if found_products or found_countries else 0.6
        }

