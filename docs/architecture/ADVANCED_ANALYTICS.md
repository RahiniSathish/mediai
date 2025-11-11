# Advanced Analytics Implementation Guide

## Overview

This document describes the enhanced analytics implementation for temporal trends, geographic patterns, product comparison, emerging trends, anomaly detection, and insight generation.

## Implementation Status

### ✅ Temporal Trend Analysis

**Location**: `backend/services/analytics_service.py` → `analyze_trends()`

**Features**:
- Monthly trend grouping using pandas `to_period('M')`
- Trend direction detection (increasing/decreasing/stable)
- Percentage change calculation
- Visualization-ready data structure (`monthly_trend` as dict records)
- Keyword filtering support

**Example Output**:
```python
{
    "trend": "increasing",
    "trend_direction": "increasing",
    "change": "+35.0%",
    "monthly_trend": [
        {"Case_Created_On": "2024-07", "Count": 12},
        {"Case_Created_On": "2024-08", "Count": 15},
        {"Case_Created_On": "2024-09", "Count": 20}
    ],
    "message": "Fatigue reports are increasing over the last 3 months."
}
```

### ✅ Geographic Pattern Detection

**Location**: `backend/services/analytics_service.py` → `analyze_geographic_patterns()`

**Features**:
- Country distribution analysis
- Hotspot detection (>20% concentration)
- Visualization-ready data structure
- Keyword filtering support

**Example Output**:
```python
{
    "distribution": [
        {"country": "Spain", "Count": 45, "Percentage": 45.0},
        {"country": "Germany", "Count": 30, "Percentage": 30.0}
    ],
    "hotspots": [...],
    "message": "Spain, Germany account for 75% of fatigue complaints."
}
```

### ✅ Product Comparison Insights

**Location**: `backend/services/analytics_service.py` → `compare_products()`

**Features**:
- Issue frequency comparison between products
- Rate calculation (% of total complaints per product)
- Comparison insights generation

**Example Output**:
```python
{
    "comparison": [
        {"trade_name": "Product X", "Count": 12, "Total": 100, "Rate_%": 12.0},
        {"trade_name": "Product Y", "Count": 8, "Total": 100, "Rate_%": 8.0}
    ],
    "insights": [
        "Product X has 12.0% nausea reports; Product Y only 8.0%."
    ]
}
```

### ✅ Emerging Trend Detection

**Location**: `backend/services/analytics_service.py` → `detect_emerging_trend()`

**Features**:
- Growth factor calculation (default 3.0x threshold)
- Recent vs baseline comparison
- Alert generation for rapid increases

**Formula**: `growth_factor = recent_count / baseline_avg`

**Example Output**:
```python
{
    "emerging": True,
    "growth_factor": 5.2,
    "recent_count": 15,
    "baseline_avg": 2.9,
    "message": "🚨 Emerging trend detected! Growth rate: 5.2x baseline"
}
```

### ✅ Statistical Anomaly Detection

**Location**: `backend/services/analytics_service.py` → `detect_statistical_anomalies()`

**Features**:
- Z-score based detection (threshold >2.5)
- P-value calculation (two-tailed)
- Applied to monthly trends automatically

**Example Output**:
```python
{
    "anomalies": [
        {
            "key": "2024-09",
            "value": 23,
            "z_score": 2.8,
            "p_value": 0.005,
            "severity": "high"
        }
    ],
    "summary": "Found 1 statistical anomalies"
}
```

### ✅ Automated Insight Discovery

**Location**: `backend/services/analytics_service.py` → `calculate_confidence_score()`

**Formula**: 
```
confidence = (statistical_sig * 0.4) + 
             (pattern_strength * 0.3) + 
             (novelty * 0.2) + 
             (evidence_quality * 0.1)
```

**Thresholds**:
- `> 0.8` = High confidence
- `0.6 - 0.8` = Review needed
- `< 0.6` = Monitor only

### ✅ Evidence-Based Validation

**Location**: `backend/agents/insight_synthesis.py` → `_build_evidence()`

**Features**:
- Supporting cases with excerpts (first 200 chars)
- Evidence quality scoring
- Total supporting cases tracking

### ✅ Business Impact Assessment

**Location**: `backend/agents/insight_synthesis.py` → `_assess_business_impact()`

**Features**:
- Safety Impact (0-10)
- Commercial Impact (0-10)
- Operational Impact (0-10)
- Regulatory Risk (0-10)
- Strategic Impact (0-10)
- Overall Impact Score (weighted average)

### ✅ Insight Prioritization

**Location**: `backend/agents/insight_synthesis.py` → `_calculate_priority()`

**Formula**:
```
Priority = (Urgency * 0.35) + 
           (Impact * 0.30) + 
           (Confidence * 0.20) + 
           (Effort * 0.15)
```

**Priority Levels**: Critical, High, Medium, Low-Medium, Low

### ✅ Insight Categorization

**Location**: `backend/services/analytics_service.py` → `categorize_insight()`

**Categories**:
- **Safety**: side effect, adverse, risk, reaction, fatigue, dizziness, nausea, allergic
- **Commercial**: packaging, pricing, availability, competitor, market, sales
- **Operational**: dosage, instruction, process, workflow, confusion, missing
- **General**: Default category

## Usage Examples

### Temporal Trend Analysis

```python
from backend.services.analytics_service import analyze_trends

results = semantic_search("fatigue reports", filters={"country": "Germany"})
trend = analyze_trends(results, keyword="fatigue")

print(trend["message"])  # "Fatigue reports are increasing over the last 3 months."
print(trend["monthly_trend"])  # Visualization-ready data
```

### Geographic Pattern Detection

```python
from backend.services.analytics_service import analyze_geographic_patterns
import pandas as pd

df = pd.DataFrame([...])  # Your inquiry data
geo = analyze_geographic_patterns(df, keyword="packaging")

print(geo["message"])  # "Spain, Germany account for 70% of packaging complaints."
```

### Product Comparison

```python
from backend.services.analytics_service import compare_products

comparison = compare_products(df, keyword="nausea")
print(comparison["insights"])  # ["Product X has 12.0% nausea reports; Product Y only 8.0%."]
```

### Emerging Trend Detection

```python
from backend.services.analytics_service import detect_emerging_trend
import pandas as pd

monthly_series = pd.Series([2, 3, 2, 3, 15])  # Last month spike
emerging = detect_emerging_trend(monthly_series, threshold=3.0)

if emerging:
    print(emerging["message"])  # "🚨 Emerging trend detected! Growth rate: 5.0x baseline"
```

### Confidence Score Calculation

```python
from backend.services.analytics_service import calculate_confidence_score

confidence = calculate_confidence_score(
    statistical_significance=0.9,  # High p-value significance
    pattern_strength=0.8,           # Strong pattern
    novelty=0.7,                    # Somewhat novel
    evidence_quality=0.9             # High quality evidence
)

print(f"Confidence: {confidence:.2f}")  # 0.85 (High confidence)
```

### Insight Categorization

```python
from backend.services.analytics_service import categorize_insight

category = categorize_insight("Patient reports severe dizziness after taking medication")
print(category)  # "Safety"

category = categorize_insight("Packaging complaints preventing patient adherence")
print(category)  # "Commercial"
```

## Integration with Multi-Agent System

All analytics functions are automatically called by the `AnalyticsAgent`:

1. **Query Understanding** → Extracts keywords
2. **Data Retrieval** → Gets relevant inquiries
3. **Analytics Agent** → Runs all analytics functions:
   - Temporal trend analysis
   - Geographic pattern detection
   - Product comparison
   - Emerging trend detection
   - Statistical anomaly detection
   - Confidence score calculation
   - Insight categorization
4. **Safety Signal Agent** → Evaluates safety concerns
5. **Insight Synthesis Agent** → Combines everything into final insight

## Visualization-Ready Data

All analytics functions return data in formats ready for visualization:

- **Monthly trends**: List of dicts with `Case_Created_On` and `Count`
- **Geographic distribution**: List of dicts with `country`, `Count`, `Percentage`
- **Product comparison**: List of dicts with `trade_name`, `Count`, `Total`, `Rate_%`

This makes it easy to create charts using Plotly, Matplotlib, or any visualization library.

## Performance Considerations

- **Temporal Analysis**: O(n log n) for sorting dates
- **Geographic Analysis**: O(n) for grouping
- **Product Comparison**: O(n) for grouping and merging
- **Emerging Trend**: O(1) for calculation
- **Anomaly Detection**: O(n) for z-score calculation

All functions are optimized for datasets up to 100K+ records.

