# Insight Card JSON Schema

## Overview

An Insight Card is the primary output of the multi-agent AI system. It represents a synthesized finding with evidence, confidence scores, and actionable recommendations.

## Schema Definition

```json
{
  "insight_id": "uuid-string",
  "title": "Fatigue reports increased 35% in Germany among elderly patients",
  "category": "Safety",
  "subcategory": "Adverse Event Trend",
  "confidence_score": 0.85,
  "priority": "High",
  "status": "pending_review",
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z",
  
  "summary": "Analysis of Product X inquiries reveals a statistically significant increase (35%) in fatigue-related reports among patients aged 65+ in Germany during Q4 2023 compared to historical baseline.",
  
  "impact_assessment": {
    "safety_impact": "Medium-High",
    "commercial_impact": "Low",
    "operational_impact": "Low",
    "regulatory_risk": "Medium",
    "affected_population": "Elderly patients (65+) in Germany",
    "estimated_cases": 45
  },
  
  "supporting_statistics": {
    "baseline_period": {
      "start": "2022-01-01",
      "end": "2023-09-30",
      "total_reports": 120,
      "fatigue_reports": 15,
      "fatigue_percentage": 12.5
    },
    "current_period": {
      "start": "2023-10-01",
      "end": "2023-12-31",
      "total_reports": 60,
      "fatigue_reports": 20,
      "fatigue_percentage": 33.3
    },
    "change": {
      "absolute_increase": 5,
      "percentage_increase": 35.0,
      "statistical_significance": {
        "p_value": 0.002,
        "test_type": "chi-square",
        "significant": true
      }
    },
    "demographics": {
      "age_group": "65+",
      "country": "Germany",
      "reporter_type": {
        "doctor": 12,
        "patient": 8
      }
    }
  },
  
  "evidence": {
    "supporting_cases": [
      {
        "inquiry_id": "uuid-123",
        "relevance_score": 0.92,
        "excerpt": "Patient reports persistent fatigue after starting Product X...",
        "case_created_on": "2023-11-15",
        "country": "Germany",
        "reporter_type": "Patient"
      },
      {
        "inquiry_id": "uuid-456",
        "relevance_score": 0.88,
        "excerpt": "Doctor notes increased fatigue complaints in elderly patients...",
        "case_created_on": "2023-11-22",
        "country": "Germany",
        "reporter_type": "Doctor"
      }
    ],
    "total_supporting_cases": 20,
    "total_reviewed_cases": 60,
    "evidence_quality_score": 0.75
  },
  
  "temporal_analysis": {
    "trend": "increasing",
    "change_points": [
      {
        "date": "2023-10-15",
        "confidence": 0.82,
        "description": "Sudden increase in fatigue reports"
      }
    ],
    "seasonality_detected": false,
    "projected_trend": {
      "next_month_estimate": 8,
      "confidence": 0.65
    }
  },
  
  "anomaly_detection": {
    "is_anomaly": true,
    "anomaly_score": 0.78,
    "method": "z-score with seasonality adjustment",
    "baseline_comparison": "2.3 standard deviations above mean"
  },
  
  "emerging_trend": {
    "is_emerging": true,
    "novelty_score": 0.65,
    "growth_rate": 0.35,
    "first_detected": "2023-10-15",
    "historical_comparison": "No similar pattern in 2021-2022 data"
  },
  
  "confidence_breakdown": {
    "statistical_significance": 0.95,
    "pattern_strength": 0.80,
    "novelty": 0.65,
    "evidence_quality": 0.75,
    "data_completeness": 0.90
  },
  
  "explain_why": {
    "reasoning_chain": [
      {
        "step": 1,
        "agent": "Query Understanding",
        "action": "Parsed query: 'safety signals for Product X'",
        "output": {
          "intent": "safety_signal_detection",
          "entities": {
            "product": "Product X",
            "timeframe": "2023-10-01 to 2023-12-31"
          }
        }
      },
      {
        "step": 2,
        "agent": "Data Retrieval",
        "action": "Executed hybrid search (semantic + BM25)",
        "output": {
          "total_matches": 60,
          "top_k": 20,
          "search_strategy": "70% semantic, 30% keyword",
          "cross_lingual_matches": 5
        }
      },
      {
        "step": 3,
        "agent": "Analytics",
        "action": "Calculated temporal trends and demographics",
        "output": {
          "trend_detected": "increasing",
          "demographic_segmentation": {
            "age_65_plus": 20,
            "age_below_65": 5
          }
        }
      },
      {
        "step": 4,
        "agent": "Safety Signal",
        "action": "Applied safety heuristics and statistical tests",
        "output": {
          "adverse_event": "fatigue",
          "severity": "mild-moderate",
          "statistical_test": "chi-square p=0.002",
          "regulatory_threshold": "exceeds 2x baseline"
        }
      },
      {
        "step": 5,
        "agent": "Insight Synthesis",
        "action": "Merged evidence and calculated confidence",
        "output": {
          "insight_generated": true,
          "confidence_score": 0.85,
          "category_assigned": "Safety"
        }
      }
    ],
    "key_factors": [
      "Statistically significant increase (p=0.002)",
      "Concentrated in specific demographic (elderly, Germany)",
      "Consistent pattern across 20 supporting cases",
      "No similar historical pattern detected"
    ],
    "limitations": [
      "Sample size is moderate (60 cases in current period)",
      "Novelty score is moderate (0.65) - some historical fatigue reports exist",
      "Projected trend has lower confidence (0.65)"
    ]
  },
  
  "recommended_actions": [
    {
      "action": "Medical review required",
      "priority": "High",
      "owner": "Medical Affairs",
      "description": "Review fatigue reports in elderly German patients for potential safety concern",
      "due_date": "2024-01-30"
    },
    {
      "action": "Monitor trend",
      "priority": "Medium",
      "owner": "Pharmacovigilance",
      "description": "Continue monitoring fatigue reports in Q1 2024",
      "due_date": "2024-04-30"
    },
    {
      "action": "Update product labeling",
      "priority": "Low",
      "owner": "Regulatory",
      "description": "Consider updating labeling if trend continues",
      "due_date": null
    }
  ],
  
  "related_insights": [
    {
      "insight_id": "uuid-789",
      "title": "Similar fatigue pattern in Austria",
      "relationship": "related",
      "similarity_score": 0.72
    }
  ],
  
  "workflow": {
    "current_stage": "pending_review",
    "assigned_to": "medical_affairs_team",
    "routing_reason": "Safety category requires medical review",
    "approval_history": [],
    "reviews": []
  },
  
  "metadata": {
    "query_that_generated": "Show me new safety signals for Product X",
    "agents_involved": [
      "query_understanding",
      "data_retrieval",
      "analytics",
      "safety_signal",
      "insight_synthesis"
    ],
    "processing_time_ms": 1250,
    "model_versions": {
      "embedding_model": "paraphrase-multilingual-MiniLM-L12-v2",
      "llm_provider": "openai",
      "llm_model": "gpt-4-turbo"
    },
    "data_sources": [
      {
        "dataset_id": "uuid-dataset-1",
        "date_range": "2022-01-01 to 2023-12-31",
        "inquiry_count": 180
      }
    ]
  }
}
```

## Example: Commercial Insight

```json
{
  "insight_id": "uuid-commercial-1",
  "title": "Packaging complaints increased 40% in Spain during Q4 2023",
  "category": "Commercial",
  "subcategory": "Product Quality",
  "confidence_score": 0.78,
  "priority": "Medium",
  
  "summary": "Packaging-related inquiries for Product Y increased significantly in Spain, primarily related to damaged boxes and missing instructions.",
  
  "impact_assessment": {
    "safety_impact": "Low",
    "commercial_impact": "Medium",
    "operational_impact": "High",
    "regulatory_risk": "Low",
    "affected_population": "Spanish market consumers",
    "estimated_cases": 32,
    "potential_revenue_impact": "Moderate - may affect customer satisfaction"
  },
  
  "supporting_statistics": {
    "baseline_period": {
      "total_reports": 50,
      "packaging_reports": 8,
      "packaging_percentage": 16.0
    },
    "current_period": {
      "total_reports": 40,
      "packaging_reports": 18,
      "packaging_percentage": 45.0
    },
    "change": {
      "percentage_increase": 40.0
    }
  },
  
  "recommended_actions": [
    {
      "action": "Investigate supply chain",
      "priority": "High",
      "owner": "Operations",
      "description": "Review packaging process for Spanish distribution"
    }
  ]
}
```

## Example: Operational Insight

```json
{
  "insight_id": "uuid-operational-1",
  "title": "Response time for inquiries increased 2x in December 2023",
  "category": "Operational",
  "subcategory": "Process Efficiency",
  "confidence_score": 0.82,
  "priority": "Medium",
  
  "summary": "Average response time for medical inquiries increased from 3 days to 6 days in December, potentially due to holiday staffing.",
  
  "impact_assessment": {
    "safety_impact": "Low",
    "commercial_impact": "Medium",
    "operational_impact": "High",
    "regulatory_risk": "Low"
  },
  
  "recommended_actions": [
    {
      "action": "Review staffing levels",
      "priority": "Medium",
      "owner": "Operations",
      "description": "Ensure adequate coverage during holiday periods"
    }
  ]
}
```

## Field Descriptions

### Core Fields
- **insight_id**: Unique identifier (UUID)
- **title**: Human-readable summary (1 sentence)
- **category**: Safety, Commercial, or Operational
- **confidence_score**: 0.0 to 1.0, calculated from multiple factors
- **priority**: Low, Medium, High, Critical
- **status**: created, pending_review, approved, rejected, action_taken, closed

### Impact Assessment
- **safety_impact**: Safety implications (Low/Medium/High)
- **commercial_impact**: Business/revenue impact
- **operational_impact**: Process/workflow impact
- **regulatory_risk**: Regulatory compliance risk

### Supporting Statistics
- **baseline_period**: Historical comparison period
- **current_period**: Period where pattern was detected
- **change**: Absolute and percentage changes
- **statistical_significance**: P-values and test results

### Evidence
- **supporting_cases**: Array of source inquiries with excerpts
- **total_supporting_cases**: Count of relevant cases
- **evidence_quality_score**: 0-1 score of evidence strength

### Explain Why
- **reasoning_chain**: Step-by-step agent execution log
- **key_factors**: Main reasons for the insight
- **limitations**: Known constraints or uncertainties

### Recommended Actions
- Array of actionable items with owners and priorities
- Can be automatically assigned based on category

### Workflow
- Tracks human review and approval process
- Includes routing and assignment information

## Usage in API

### Create Insight (POST /api/v1/insights)
Request body: Query string
Response: Insight Card JSON

### Get Insight (GET /api/v1/insights/{insight_id})
Response: Insight Card JSON

### Update Insight Status (PATCH /api/v1/insights/{insight_id}/status)
Request body:
```json
{
  "status": "approved",
  "reason": "Valid safety signal",
  "user_id": "user-123"
}
```

### Get Explain Why (GET /api/v1/insights/{insight_id}/explain)
Response: Expanded reasoning chain with more detail

