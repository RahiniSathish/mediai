# System Architecture

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend Layer                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   Dashboard  │  │   Chatbot UI │  │  File Upload │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    API Gateway Layer                         │
│              (FastAPI/Flask REST API)                        │
└─────────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
        ▼                   ▼                   ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ Data Mgmt    │  │ Multi-Agent  │  │ Human-in-    │
│ Service      │  │ Orchestrator │  │ Loop Service │
└──────────────┘  └──────────────┘  └──────────────┘
        │                   │                   │
        │         ┌──────────┴──────────┐       │
        │         │                     │       │
        ▼         ▼                     ▼       ▼
┌──────────────┐ ┌──────────────────────────────┐
│ File Storage │ │      AI Agent System          │
│ (CSV/Excel)  │ │  ┌──────────────────────────┐ │
└──────────────┘ │  │ Query Understanding      │ │
                 │  │ Data Retrieval           │ │
┌──────────────┐ │  │ Analytics                │ │
│  Database    │ │  │ Safety Signal            │ │
│ (PostgreSQL) │ │  │ Insight Synthesis        │ │
└──────────────┘ │  └──────────────────────────┘ │
                 └──────────────────────────────┘
        │
        ▼
┌──────────────┐
│ Vector DB    │
│ (Embeddings) │
└──────────────┘
```

## Multi-Agent Workflow

```
User Query
    │
    ▼
┌─────────────────────┐
│ Query Understanding │ → Parse intent, extract entities
│ Agent               │
└─────────────────────┘
    │
    ▼
┌─────────────────────┐
│ Data Retrieval      │ → Semantic search, filtering
│ Agent               │
└─────────────────────┘
    │
    ├─────────────────┬─────────────────┐
    ▼                 ▼                 ▼
┌──────────┐  ┌──────────┐  ┌──────────┐
│Analytics │  │  Safety  │  │ Business │
│ Agent    │  │  Signal  │  │  Impact  │
│          │  │  Agent   │  │  Agent   │
└──────────┘  └──────────┘  └──────────┘
    │                 │                 │
    └─────────────────┴─────────────────┘
                    │
                    ▼
            ┌───────────────┐
            │   Insight     │
            │  Synthesis    │
            │   Agent       │
            └───────────────┘
                    │
                    ▼
            Final Report/Insight
```

## Data Flow

```
1. File Upload → Validation → PII Redaction → Storage
2. Batch Processing → Chunking → Embedding Generation → Vector DB
3. User Query → Agent Orchestration → Multi-step Analysis → Results
4. Results → Human Review → Approval/Rejection → Feedback Loop
```

## Component Responsibilities

### Data Management Service
- File upload handling
- CSV/Excel parsing
- Data validation
- PII detection and redaction
- Batch processing orchestration

### Multi-Agent Orchestrator
- Coordinates agent execution
- Manages agent communication
- Handles error recovery
- Tracks execution context

### Query Understanding Agent
- Natural language parsing
- Intent classification
- Entity extraction (products, countries, dates)
- Query refinement

### Data Retrieval Agent
- Semantic search in vector database
- Keyword filtering
- Cross-lingual matching
- Relevance scoring

### Analytics Agent
- Pattern detection
- Trend analysis
- Statistical correlation
- Temporal analysis

### Safety Signal Agent
- Medical terminology recognition
- Adverse event detection
- Severity assessment
- Regulatory compliance checking

### Insight Synthesis Agent
- Multi-source data aggregation
- Report generation
- Confidence scoring
- Explanation generation

### Human-in-the-Loop Service
- Workflow management
- Approval routing
- Audit logging
- Feedback collection
- Status tracking

