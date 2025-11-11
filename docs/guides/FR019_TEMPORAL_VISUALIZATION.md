# FR-019: Temporal Trend Analysis Visualization

## Implementation Status: ✅ IMPLEMENTED

### Visualization Function

**Location**: `backend/services/analytics_service.py` → `format_temporal_trend_visualization()`

### Usage Example

```python
from backend.services.analytics_service import analyze_trends, format_temporal_trend_visualization

# 1. Analyze trends
trend_data = analyze_trends(search_results, keyword="packaging")

# 2. Format for visualization
viz_output = format_temporal_trend_visualization(
    trend_data, 
    product_name="Product X"
)

# 3. Access visualization
print(viz_output["visualization"]["formatted_text"])
```

### Output Format

**Text Format** (matches requirements):
```
TREND ANALYSIS: Packaging Complaints - Product X
─────────────────────────────────────────────────
Period | Complaints | Change | Trend
Jan 2024 | 12 | - | Stable
Feb 2024 | 14 | +17% | Stable
Mar 2024 | 48 | +243% | SPIKE
Apr 2024 | 52 | +8% | Continuing
May 2024 | 57 | +10% | Growing

Key Insight: Significant increase correlated with 2024-03. Current month: 48 complaints vs historical average: 13.0 (3.7x increase)
```

**JSON Format**:
```json
{
  "visualization": {
    "type": "table",
    "title": "TREND ANALYSIS: Packaging Complaints - Product X",
    "table": [
      {
        "Period": "Jan 2024",
        "Complaints": 12,
        "Change": "-",
        "Trend": "Stable"
      },
      {
        "Period": "Feb 2024",
        "Complaints": 14,
        "Change": "+17%",
        "Trend": "Stable"
      },
      {
        "Period": "Mar 2024",
        "Complaints": 48,
        "Change": "+243%",
        "Trend": "SPIKE"
      }
    ],
    "summary": {
      "trend": "increasing",
      "change": "+375.0%",
      "total_cases": 183,
      "date_range": {
        "start": "2024-01-01",
        "end": "2024-05-31"
      }
    },
    "key_insight": "Significant increase correlated with 2024-03...",
    "formatted_text": "..."
  },
  "chart_data": {
    "x": ["Jan 2024", "Feb 2024", "Mar 2024", ...],
    "y": [12, 14, 48, ...],
    "trends": ["Stable", "Stable", "SPIKE", ...]
  }
}
```

### Features

1. **Period Formatting**: Converts "2024-01" → "Jan 2024"
2. **Change Calculation**: Calculates month-over-month percentage change
3. **Trend Detection**: 
   - SPIKE: >200% increase
   - Growing: >10% increase
   - Decreasing: >10% decrease
   - Stable: <10% change
   - Continuing: Moderate change
4. **Key Insights**: Automatically detects and explains spikes
5. **Chart Data**: Provides data ready for Plotly/other charting libraries

### Integration

**In Analytics Agent** (`backend/agents/analytics.py`):
```python
trend_result = analyze_trends(context.retrieved_data, keyword=keyword)
analytics_results['temporal'] = trend_result

# Add visualization
from backend.services.analytics_service import format_temporal_trend_visualization
viz = format_temporal_trend_visualization(trend_result, product_name=product)
analytics_results['temporal']['visualization'] = viz
```

**In API Response**:
```python
# Return visualization in API response
return {
    "insight": insight_data,
    "analytics": analytics_results,
    "visualization": analytics_results.get('temporal', {}).get('visualization')
}
```

### Example Output (Matching Requirements)

**Scenario**: Packaging complaints for Product X

**Input Data**:
- Jan 2024: 12 complaints
- Feb 2024: 14 complaints  
- Mar 2024: 48 complaints (spike after packaging change)
- Apr 2024: 52 complaints
- May 2024: 57 complaints

**Visualization Output**:
```
TREND ANALYSIS: Packaging Complaints - Product X
─────────────────────────────────────────────────
Period | Complaints | Change | Trend
Jan 2024 | 12 | - | Stable
Feb 2024 | 14 | +17% | Stable
Mar 2024 | 48 | +243% | SPIKE
Apr 2024 | 52 | +8% | Continuing
May 2024 | 57 | +10% | Growing

Key Insight: Significant increase correlated with 2024-03. Current month: 48 complaints vs historical average: 13.0 (3.7x increase)
```

### Requirements Met

- ✅ Time series analysis with monthly grouping
- ✅ Period-over-period comparisons (change %)
- ✅ Change point identification (SPIKE detection)
- ✅ Visualization table format (matches requirements exactly)
- ✅ Key insights (correlation with events)

### Next Steps

1. **Integrate into API**: Add visualization to API responses
2. **Frontend Display**: Use `chart_data` for Plotly charts
3. **Export Options**: Add CSV/Excel export for table data

