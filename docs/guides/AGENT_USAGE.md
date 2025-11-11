# Agent Usage Guide

## Two Ways to Use Agents

### 1. **Use LangGraph Orchestrator** (Recommended for Full Workflow)

Use the orchestrator for complete multi-agent workflows:

```python
from backend.agents.langgraph_orchestrator import LangGraphOrchestrator

# Initialize orchestrator
orchestrator = LangGraphOrchestrator()

# Process query through full workflow
result = await orchestrator.process_query("Show me safety patterns for Tramadol in Germany")

# Result includes complete insight with all agent outputs
print(result["title"])
print(result["key_findings"])
print(result["execution_log"])  # See all agent steps
```

**Workflow:**
```
Query → QueryUnderstandingAgent → DataRetrievalAgent → AnalyticsAgent 
→ [Conditional] SafetySignalAgent → InsightSynthesisAgent → Final Insight
```

### 2. **Use Individual Agents Standalone** (For Testing or Custom Workflows)

Use agents directly for testing, debugging, or custom workflows:

```python
from backend.agents.query_understanding import QueryUnderstandingAgent
from backend.agents.data_retrieval import DataRetrievalAgent
from backend.agents.analytics import AnalyticsAgent
from backend.agents.safety_signal import SafetySignalAgent
from backend.agents.insight_synthesis import InsightSynthesisAgent
from backend.agents.base_agent import AgentContext

# Initialize agents
query_agent = QueryUnderstandingAgent()
retrieval_agent = DataRetrievalAgent()
analytics_agent = AnalyticsAgent()
safety_agent = SafetySignalAgent()
synthesis_agent = InsightSynthesisAgent()

# Use QueryUnderstandingAgent standalone
context = AgentContext(query="Show me safety patterns for Tramadol")
result = await query_agent.execute(context)

print(result.output)  # {"intent": "safety_patterns", "entities": {...}, ...}
print(result.success)  # True/False
print(result.confidence)  # 0.0-1.0

# Use DataRetrievalAgent standalone
context.filters = {"trade_name": "Tramadol", "country": "Germany"}
result = await retrieval_agent.execute(context)

print(f"Retrieved {len(context.retrieved_data)} records")
print(result.output)  # {"total_matches": 50, "results": [...]}

# Use AnalyticsAgent standalone
result = await analytics_agent.execute(context)

print(context.analytics_results)  # {"temporal": {...}, "geographic": {...}, ...}
```

## Architecture

### How It Works

**LangGraph Orchestrator** uses the **same agent classes** you can use standalone:

```python
class EnhancedLangGraphOrchestrator:
    def __init__(self):
        # Initialize agent instances (same classes you can use standalone)
        self.query_agent = QueryUnderstandingAgent()
        self.retrieval_agent = DataRetrievalAgent()
        self.analytics_agent = AnalyticsAgent()
        self.safety_agent = SafetySignalAgent()
        self.synthesis_agent = InsightSynthesisAgent()
        
        # Build LangGraph state machine
        self.graph = self._build_graph()
```

**Benefits:**
- ✅ Agents can be used standalone for testing
- ✅ Agents can be used within LangGraph for orchestration
- ✅ No code duplication
- ✅ Consistent behavior
- ✅ Easy to test individual agents

## Usage Examples

### Example 1: Full Workflow (Recommended)

```python
from backend.agents.langgraph_orchestrator import LangGraphOrchestrator

orchestrator = LangGraphOrchestrator()
insight = await orchestrator.process_query("What should we worry about?")

# Complete insight with all agent outputs
print(insight["title"])
print(insight["key_findings"])
print(insight["execution_log"])  # All agent steps
```

### Example 2: Test Individual Agent

```python
from backend.agents.query_understanding import QueryUnderstandingAgent
from backend.agents.base_agent import AgentContext

# Test query understanding only
agent = QueryUnderstandingAgent()
context = AgentContext(query="Show me safety patterns for Tramadol")
result = await agent.execute(context)

print(result.output["intent"])  # "safety_patterns"
print(result.output["entities"])  # {"products": ["Tramadol"], ...}
print(result.confidence)  # 0.92
```

### Example 3: Custom Workflow

```python
from backend.agents.query_understanding import QueryUnderstandingAgent
from backend.agents.data_retrieval import DataRetrievalAgent
from backend.agents.base_agent import AgentContext

# Custom workflow: Only query understanding + data retrieval
query_agent = QueryUnderstandingAgent()
retrieval_agent = DataRetrievalAgent()

context = AgentContext(query="Show me Tramadol inquiries")
await query_agent.execute(context)
await retrieval_agent.execute(context)

# Now you have retrieved_data without full analysis
print(f"Found {len(context.retrieved_data)} inquiries")
```

### Example 4: Debug Specific Agent

```python
from backend.agents.analytics import AnalyticsAgent
from backend.agents.base_agent import AgentContext

# Debug analytics agent with sample data
agent = AnalyticsAgent()
context = AgentContext(
    query="Test query",
    retrieved_data=[
        {"description": "Patient reported dizziness", "metadata": {"country": "Germany"}},
        {"description": "Patient reported nausea", "metadata": {"country": "Spain"}}
    ]
)

result = await agent.execute(context)
print(context.analytics_results)  # See analytics output
print(result.confidence)  # Check confidence
```

## When to Use Each Approach

### Use LangGraph Orchestrator When:
- ✅ Processing user queries (production)
- ✅ Need complete workflow
- ✅ Want automatic agent coordination
- ✅ Need execution logging
- ✅ Want state management

### Use Individual Agents When:
- ✅ Testing specific agent
- ✅ Debugging agent behavior
- ✅ Custom workflows
- ✅ Unit testing
- ✅ Development/debugging

## Agent Classes Available

All agents inherit from `BaseAgent` and can be used standalone:

1. **QueryUnderstandingAgent** (`query_understanding.py`)
   - Parses queries, extracts intent, entities, filters

2. **DataRetrievalAgent** (`data_retrieval.py`)
   - Retrieves data using semantic search

3. **AnalyticsAgent** (`analytics.py`)
   - Analyzes patterns (temporal, geographic, demographic)

4. **SafetySignalAgent** (`safety_signal.py`)
   - Detects safety signals

5. **InsightSynthesisAgent** (`insight_synthesis.py`)
   - Combines findings into final insight

## Summary

✅ **Use LangGraph Orchestrator** for production workflows
✅ **Use Individual Agents** for testing, debugging, or custom workflows
✅ **Same agent classes** work in both contexts
✅ **No code duplication** - agents are reusable

Both approaches use the same underlying agent classes, so you get consistency and flexibility!

