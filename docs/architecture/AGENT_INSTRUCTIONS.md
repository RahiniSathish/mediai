# Agent Instructions - Individual Agent Guides

## 📋 Table of Contents

1. [Query Understanding Agent](#query-understanding-agent)
2. [Data Retrieval Agent](#data-retrieval-agent)
3. [Analytics Agent](#analytics-agent)
4. [Safety Signal Agent](#safety-signal-agent)
5. [Insight Synthesis Agent](#insight-synthesis-agent)
6. [Agent Orchestrator](#agent-orchestrator)

---

## 1. Query Understanding Agent

### Purpose
Converts natural language queries into structured analytical requests.

### What It Does
- Parses user queries in natural language
- Extracts intent (what the user wants)
- Identifies entities (products, countries, symptoms)
- Creates filters for data retrieval
- Determines analysis type

### Input
```python
context = AgentContext(query="Show me Tramadol side effects in Germany")
```

### Output
```python
{
    "intent": "safety_patterns",
    "entities": {
        "products": ["Tramadol"],
        "countries": ["Germany"],
        "symptoms": ["side effects"]
    },
    "filters": {
        "trade_name": "Tramadol",
        "country": "Germany"
    },
    "analysis_type": "emerging_trends"
}
```

### How to Use

```python
from backend.agents.query_understanding import QueryUnderstandingAgent
from backend.agents.base_agent import AgentContext

agent = QueryUnderstandingAgent()
context = AgentContext(query="Your query here")
result = await agent.execute(context)

# Access results
intent = result.output.get("intent")
filters = result.output.get("filters")
entities = result.output.get("entities")
```

### Supported Query Types

| Query Type | Example | Intent Extracted |
|------------|---------|------------------|
| Safety | "Show me side effects" | `safety_patterns` |
| Trend | "What are the trends?" | `trend_analysis` |
| Comparison | "Compare Product X vs Y" | `comparison` |
| General | "Show me complaints" | `simple_search` |

### Key Features
- ✅ LLM-based parsing (when API available)
- ✅ Rule-based fallback (when LLM unavailable)
- ✅ Extracts products, countries, symptoms
- ✅ Creates structured filters
- ✅ Handles multilingual queries

### Testing
```bash
python3 test_agent_010_query_understanding.py
```

---

## 2. Data Retrieval Agent

### Purpose
Retrieves relevant inquiries using RAG-powered semantic search.

### What It Does
- Takes filters from QueryUnderstandingAgent
- Performs semantic search across all inquiries
- Applies filters (product, country, symptom)
- Returns relevant inquiry records

### Input
```python
context = AgentContext(query="Tramadol in Germany")
context.filters = {"trade_name": "Tramadol", "country": "Germany"}
```

### Output
```python
{
    "total_matches": 12,
    "results": [
        {
            "id": "uuid",
            "description": "Patient reported...",
            "metadata": {
                "trade_name": "Tramadol",
                "country": "Germany",
                "reporter_type": "Patient"
            }
        },
        ...
    ],
    "filters_applied": {
        "trade_name": "Tramadol",
        "country": "Germany"
    }
}
```

### How to Use

```python
from backend.agents.data_retrieval import DataRetrievalAgent
from backend.agents.base_agent import AgentContext

agent = DataRetrievalAgent()
context = AgentContext(query="Your query")
context.filters = {"country": "Germany"}  # Optional filters

result = await agent.execute(context)

# Access results
matches = result.output.get("total_matches")
results = result.output.get("results")
filters = result.output.get("filters_applied")
```

### Filter Types Supported

| Filter Type | Example | How It Works |
|-------------|---------|--------------|
| Product | `{"trade_name": "Tramadol"}` | Filters by product name |
| Country | `{"country": "Germany"}` | Filters by country |
| Reporter | `{"reporter_type": "Patient"}` | Filters by reporter type |
| Symptom | `{"symptom": "dizziness"}` | Post-filters by symptom keywords |
| Multiple | `{"trade_name": "X", "country": "Y"}` | Applies all filters with AND |

### Key Features
- ✅ Semantic search (meaning-based, not just keywords)
- ✅ Filter application (product, country, reporter)
- ✅ Post-processing (symptom filtering)
- ✅ Returns top 20 results for display
- ✅ Updates context with retrieved_data

### Testing
```bash
python3 test_agent_011_data_retrieval.py
```

---

## 3. Analytics Agent

### Purpose
Analyzes retrieved data to find patterns, trends, and correlations.

### What It Does
- Analyzes temporal patterns (trends over time)
- Detects geographic concentrations
- Identifies demographic patterns
- Finds cross-dimensional correlations

### Input
```python
context.retrieved_data = [
    {
        "id": "uuid",
        "description": "...",
        "metadata": {
            "country": "Germany",
            "trade_name": "Tramadol",
            "case_created_on": "2024-07-24"
        }
    },
    ...
]
```

### Output
```python
{
    "temporal": {
        "trend": "increasing",
        "slope": 0.35,
        "p_value": 0.05,
        "total_cases": 12
    },
    "geographic": {
        "distribution": {"Germany": 12, "Spain": 5},
        "concentrations": {"Germany": 0.75}
    },
    "demographic": {
        "reporter_distribution": {"Patient": 8, "HCP": 4}
    },
    "cross_dimensional": [
        {
            "type": "product_country",
            "patterns": {("Tramadol", "Germany"): 12}
        }
    ]
}
```

### How to Use

```python
from backend.agents.analytics import AnalyticsAgent
from backend.agents.base_agent import AgentContext

agent = AnalyticsAgent()
context = AgentContext(query="Analyze trends")
context.retrieved_data = [...]  # From DataRetrievalAgent

result = await agent.execute(context)

# Access analytics
temporal = result.output.get("temporal")
geographic = result.output.get("geographic")
demographic = result.output.get("demographic")
```

### Analysis Types

| Type | What It Detects | Example Output |
|------|-----------------|----------------|
| Temporal | Trends over time | "35% increase in Q3" |
| Geographic | Country concentrations | "75% in Germany" |
| Demographic | Reporter patterns | "60% from patients" |
| Cross-dimensional | Product-country correlations | "Tramadol-Germany cluster" |

### Key Features
- ✅ Temporal trend detection
- ✅ Geographic pattern analysis
- ✅ Demographic segmentation
- ✅ Cross-dimensional correlations
- ✅ Statistical significance testing

### Testing
```bash
python3 test_agent_012_analytics.py
```

---

## 4. Safety Signal Agent

### Purpose
Detects and validates medical safety concerns from inquiry data.

### What It Does
- Scans descriptions for safety-related terms
- Identifies emerging safety patterns
- Calculates confidence scores
- Flags high-risk signals

### Input
```python
context.retrieved_data = [
    {
        "description": "Patient reported dizziness after taking Tramadol",
        "metadata": {"trade_name": "Tramadol"}
    },
    ...
]
```

### Output
```python
{
    "signals": [
        {
            "type": "safety_concern",
            "description": "Increased dizziness reports",
            "confidence": 0.75,
            "evidence_count": 5
        }
    ],
    "high_risk": false,
    "confidence": 0.75,
    "total_cases_analyzed": 12
}
```

### How to Use

```python
from backend.agents.safety_signal import SafetySignalAgent
from backend.agents.base_agent import AgentContext

agent = SafetySignalAgent()
context = AgentContext(query="Safety signals")
context.retrieved_data = [...]  # From DataRetrievalAgent

result = await agent.execute(context)

# Access safety signals
signals = result.output.get("signals")
high_risk = result.output.get("high_risk")
confidence = result.output.get("confidence")
```

### Safety Terms Detected

| Term | Keywords | Example |
|------|----------|---------|
| Fatigue | fatigue, tired, exhausted | "Patient reported fatigue" |
| Dizziness | dizziness, dizzy, vertigo | "Patient felt dizzy" |
| Nausea | nausea, nauseous, vomiting | "Patient experienced nausea" |
| Allergic | allergic, allergy, reaction | "HCP observed allergic reaction" |
| Bleeding | bleeding, hemorrhage | "Patient reported bleeding" |

### Key Features
- ✅ Safety term detection
- ✅ Pattern recognition
- ✅ Confidence scoring
- ✅ High-risk flagging
- ✅ Evidence collection

### Testing
```bash
python3 test_agent_013_safety_signal.py
```

---

## 5. Insight Synthesis Agent

### Purpose
Combines findings from all agents into a coherent, actionable insight.

### What It Does
- Takes outputs from all previous agents
- Synthesizes into single insight card
- Generates title, summary, findings
- Provides recommended actions

### Input
```python
context.user_intent = "safety_patterns"
context.retrieved_data = [...]  # From DataRetrievalAgent
context.analytics_results = {...}  # From AnalyticsAgent
context.safety_signals = [...]  # From SafetySignalAgent
```

### Output
```python
{
    "id": "uuid",
    "title": "Emerging Safety Signal - Tramadol in Germany",
    "category": "Safety",
    "confidence_score": 0.85,
    "summary": "35% increase in fatigue reports...",
    "key_findings": [
        "12 Tramadol cases in Germany",
        "75% increase in Q3",
        "Primarily patient-reported"
    ],
    "recommended_actions": [
        "Review medical affairs",
        "Consider market communication"
    ],
    "supporting_cases": ["uuid1", "uuid2", ...],
    "status": "pending_review"
}
```

### How to Use

```python
from backend.agents.insight_synthesis import InsightSynthesisAgent
from backend.agents.base_agent import AgentContext

agent = InsightSynthesisAgent()
context = AgentContext(query="Your query")

# Context should have data from previous agents
context.user_intent = "safety_patterns"
context.retrieved_data = [...]
context.analytics_results = {...}
context.safety_signals = [...]

result = await agent.execute(context)

# Access insight
insight = result.output
title = insight.get("title")
category = insight.get("category")
confidence = insight.get("confidence_score")
```

### Insight Categories

| Category | When Used | Example |
|----------|-----------|---------|
| Safety | Safety-related queries | "Emerging side effect patterns" |
| Commercial | Packaging/commercial issues | "Packaging complaints" |
| Operational | General inquiries | "Show me all complaints" |

### Key Features
- ✅ LLM-based synthesis (when available)
- ✅ Fallback synthesis (when LLM unavailable)
- ✅ Generates structured insight card
- ✅ Includes confidence scoring
- ✅ Provides actionable recommendations

### Testing
```bash
python3 test_agent_014_insight_synthesis.py
```

---

## 6. Agent Orchestrator

### Purpose
Coordinates all agents, manages shared context, and routes dynamically.

### What It Does
- Runs agents in correct sequence
- Passes shared context between agents
- Routes dynamically based on query type
- Combines all results into final insight

### Input
```python
query = "Show me emerging side effect patterns for Tramadol in Germany"
```

### Output
```python
{
    "id": "uuid",
    "title": "Emerging Safety Signal - Tramadol",
    "category": "Safety",
    "confidence_score": 0.85,
    "summary": "...",
    "execution_log": [
        {"step": 1, "agent": "QueryUnderstandingAgent", "status": "success"},
        {"step": 2, "agent": "DataRetrievalAgent", "status": "success", "matches": 12},
        {"step": 3, "agent": "AnalyticsAgent", "status": "success"},
        {"step": 4, "agent": "SafetySignalAgent", "status": "success"},
        {"step": 5, "agent": "InsightSynthesisAgent", "status": "success"}
    ],
    "reasoning_chain": [...]
}
```

### How to Use

```python
from backend.agents.langgraph_orchestrator import LangGraphOrchestrator

orchestrator = LangGraphOrchestrator()
result = await orchestrator.process_query("Your query here")

# Access results
insight = result
title = result.get("title")
execution_log = result.get("execution_log")
reasoning_chain = result.get("reasoning_chain")
```

### Workflow Steps

1. **QueryUnderstandingAgent** (Always first)
   - Parses query
   - Extracts intent, entities, filters

2. **DataRetrievalAgent** (Always second)
   - Retrieves relevant data
   - Applies filters

3. **AnalyticsAgent** (Always third)
   - Analyzes patterns
   - Detects trends

4. **SafetySignalAgent** (Conditional - Dynamic routing)
   - Only runs for safety-related queries
   - Detects safety signals

5. **InsightSynthesisAgent** (Always last)
   - Combines all findings
   - Generates final insight

### Dynamic Routing

| Query Type | Agents Executed |
|------------|-----------------|
| Safety query | All 5 agents (includes SafetySignalAgent) |
| Commercial query | 4 agents (skips SafetySignalAgent) |
| General query | 4 agents (skips SafetySignalAgent) |

### Key Features
- ✅ Coordinated workflow
- ✅ Shared context
- ✅ Dynamic routing
- ✅ Error handling
- ✅ Execution logging

### Testing
```bash
python3 test_agent_orchestrator.py
```

---

## 🧪 Testing All Agents

### Individual Agent Tests
```bash
# Test each agent separately
python3 test_agent_010_query_understanding.py
python3 test_agent_011_data_retrieval.py
python3 test_agent_012_analytics.py
python3 test_agent_013_safety_signal.py
python3 test_agent_014_insight_synthesis.py
python3 test_agent_orchestrator.py
```

### Test All Agents Together
```bash
python3 test_all_agents.py
```

### Interactive Testing
```bash
python3 test_multi_agent_interactive.py
```

---

## 📚 Quick Reference

### Agent Execution Order
1. QueryUnderstandingAgent → Extract intent & filters
2. DataRetrievalAgent → Retrieve data
3. AnalyticsAgent → Analyze patterns
4. SafetySignalAgent → Check safety (if needed)
5. InsightSynthesisAgent → Generate insight

### Context Flow
```
QueryUnderstandingAgent → context.filters, context.entities
DataRetrievalAgent → context.retrieved_data
AnalyticsAgent → context.analytics_results
SafetySignalAgent → context.safety_signals
InsightSynthesisAgent → Final insight
```

### Common Patterns

**Product Query:**
```python
query = "Show me Aspirin complaints"
# QueryUnderstandingAgent extracts: {"trade_name": "Aspirin"}
# DataRetrievalAgent filters by: trade_name
```

**Country Query:**
```python
query = "What are the trends in Spain?"
# QueryUnderstandingAgent extracts: {"country": "Spain"}
# DataRetrievalAgent filters by: country
```

**Safety Query:**
```python
query = "Show me safety signals"
# QueryUnderstandingAgent extracts: intent="safety_patterns"
# SafetySignalAgent runs (dynamic routing)
```

---

**Each agent works independently and can be tested separately!** ✅

