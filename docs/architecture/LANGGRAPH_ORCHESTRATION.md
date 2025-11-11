# LangGraph Multi-Agent Orchestration

## Overview

The multi-agent orchestration system has been upgraded from rule-based logic to **LLM-powered AI agents** using **LangGraph**, a state machine-based framework for multi-agent workflows.

## What Changed

### Before (Rule-Based)
- Agents used hardcoded rules and keyword matching
- Sequential workflow with simple conditional routing
- Limited intelligence and adaptability

### After (LLM-Powered with LangGraph)
- **LangGraph State Machine**: Intelligent workflow orchestration with conditional routing
- **LLM-Powered Agents**: Each agent uses LLMs for intelligent decision-making
- **Dynamic Routing**: LLM decides when to run safety analysis vs. direct synthesis
- **Tool Integration**: Agents can use analytics tools and services
- **State Management**: Shared state across agents with proper context passing

## Architecture

```
Query → QueryUnderstandingAgent (LLM)
      → DataRetrievalAgent (LLM + Tools)
      → AnalyticsAgent (LLM + Analytics Tools)
      → [Conditional] SafetySignalAgent (LLM)
      → InsightSynthesisAgent (LLM)
      → Final Insight
```

## Key Features

1. **Intelligent Query Understanding**: LLM parses natural language queries
2. **Smart Data Retrieval**: LLM analyzes and summarizes retrieved data
3. **Enhanced Analytics**: LLM interprets statistical results and identifies patterns
4. **Dynamic Safety Detection**: LLM decides when safety analysis is needed
5. **Comprehensive Synthesis**: LLM combines all findings into actionable insights

## Installation

```bash
pip install -r requirements.txt
```

The new dependencies include:
- `langgraph` - State machine framework
- `langchain` - LLM framework
- `langchain-openai` - OpenAI integration
- `langchain-core` - Core LangChain components

## Usage

The system automatically uses LangGraph if available, with fallback to the old orchestrator:

```python
from backend.services.insight_service import generate_insight_from_query

# Automatically uses LangGraph orchestrator
insight = await generate_insight_from_query("Show me safety patterns for Tramadol in Germany")
```

## Configuration

Ensure your `.env` file has LLM configuration:

```env
# OpenAI (standard)
OPENAI_API_KEY=your_key_here

# OR Azure OpenAI
AZURE_OPENAI_ENDPOINT=https://your-endpoint.openai.azure.com/
AZURE_OPENAI_API_KEY=your_key_here
AZURE_OPENAI_DEPLOYMENT_NAME=your_deployment_name
AZURE_OPENAI_API_VERSION=2023-05-15
```

## Agent Details

### 1. QueryUnderstandingAgent
- **LLM-powered**: Parses natural language queries
- **Extracts**: Intent, entities, filters, analysis type
- **Output**: Structured query understanding

### 2. DataRetrievalAgent
- **LLM-powered**: Analyzes retrieved data
- **Tools**: Semantic search service
- **Output**: Retrieved data + LLM summary

### 3. AnalyticsAgent
- **LLM-powered**: Interprets analytics results
- **Tools**: Analytics service functions
- **Output**: Pattern analysis + LLM insights

### 4. SafetySignalAgent (Conditional)
- **LLM-powered**: Detects safety signals
- **Dynamic Routing**: Only runs when needed
- **Output**: Safety signals + risk assessment

### 5. InsightSynthesisAgent
- **LLM-powered**: Combines all findings
- **Output**: Comprehensive insight card

## State Machine Flow

LangGraph uses a state machine with:
- **Nodes**: Each agent is a node
- **Edges**: Define workflow transitions
- **Conditional Edges**: LLM decides routing (safety vs. synthesis)
- **State**: Shared context across all agents

## Benefits

1. **Intelligence**: LLMs provide context-aware analysis
2. **Flexibility**: Dynamic routing based on query content
3. **Scalability**: Easy to add new agents or modify workflow
4. **Maintainability**: Clear state machine visualization
5. **Robustness**: Fallback to old orchestrator if LangGraph unavailable

## Migration Notes

- **LangGraph orchestrator** (`backend/agents/langgraph_orchestrator.py`) is now the only orchestrator
- Old rule-based orchestrator has been removed
- All agents are now LLM-powered through LangGraph state machine
- Same interface: `process_query(query: str) -> dict`
- No changes needed to calling code

## Testing

Test the new orchestrator:

```python
from backend.agents.langgraph_orchestrator import LangGraphOrchestrator

orchestrator = LangGraphOrchestrator()
result = await orchestrator.process_query("Show me safety patterns")
print(result)
```

## Troubleshooting

### Import Errors
If you see `ImportError: LangGraph not installed`:
```bash
pip install langgraph langchain langchain-openai langchain-core
```

### LLM Configuration Errors
Ensure your `.env` file has valid OpenAI or Azure OpenAI credentials.

### Fallback Behavior
LangGraph is required. If not installed, the system will raise an ImportError. Install dependencies:
```bash
pip install langgraph langchain langchain-openai langchain-core
```

## Future Enhancements

- Add more specialized agents (e.g., RegulatoryAgent, CommercialAgent)
- Implement agent-to-agent communication protocols
- Add streaming responses for real-time updates
- Implement agent memory for conversation context
- Add tool calling for more complex operations

