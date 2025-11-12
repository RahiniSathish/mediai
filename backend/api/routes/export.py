"""
Export routes for CSV/Excel export
"""
from fastapi import APIRouter, Query, HTTPException
from fastapi.responses import Response
from typing import Optional
import pandas as pd
from io import BytesIO
import json
from backend.database.insight_store import list_insights

router = APIRouter()

@router.get("/export/csv")
async def export_csv(
    category: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    min_confidence: Optional[float] = Query(None),
    limit: int = Query(1000, ge=1, le=10000),
    include_pii: bool = Query(False),
    anonymize: bool = Query(True),
):
    """
    Export insights to CSV
    
    Query Parameters:
    - category: Filter by category
    - status: Filter by status
    - min_confidence: Minimum confidence score
    - limit: Maximum number of records (1-10000)
    - include_pii: Include PII data (not recommended)
    - anonymize: Anonymize patient data (default: True)
    """
    try:
        # Get insights
        insights_result = list_insights(
            category=category,
            status=status,
            min_confidence=min_confidence,
            limit=limit,
        )
        
        insights = insights_result.get("insights", []) if isinstance(insights_result, dict) else []
        
        if not insights:
            raise HTTPException(status_code=404, detail="No data to export")
        
        # Prepare data for export
        export_data = []
        for insight in insights:
            row = {
                "ID": insight.get("id", ""),
                "Title": insight.get("title", ""),
                "Category": insight.get("category", ""),
                "Confidence": insight.get("confidence_score", 0),
                "Status": insight.get("status", ""),
                "Created At": insight.get("created_at", ""),
                "Summary": insight.get("summary", "")[:200],  # Truncate long summaries
            }
            
            # Add priority/urgency
            priority = insight.get("priority", {})
            if priority:
                row["Urgency"] = priority.get("urgency", "")
                row["Priority"] = priority.get("priority", "")
            
            # Add evidence count
            evidence = insight.get("evidence", {})
            if evidence:
                supporting_cases = evidence.get("supporting_cases", [])
                row["Supporting Cases"] = len(supporting_cases)
            
            export_data.append(row)
        
        # Create DataFrame
        df = pd.DataFrame(export_data)
        
        # Anonymize if requested
        if anonymize and not include_pii:
            # Remove any PII-like columns
            pii_columns = ["Patient Name", "Patient ID", "Email", "Phone"]
            df = df.drop(columns=[col for col in pii_columns if col in df.columns], errors="ignore")
        
        # Convert to CSV
        csv_buffer = BytesIO()
        df.to_csv(csv_buffer, index=False)
        csv_buffer.seek(0)
        
        return Response(
            content=csv_buffer.getvalue(),
            media_type="text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="insights_export_{pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")}.csv"'
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

@router.get("/export/excel")
async def export_excel(
    category: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    min_confidence: Optional[float] = Query(None),
    limit: int = Query(1000, ge=1, le=10000),
    include_pii: bool = Query(False),
    anonymize: bool = Query(True),
):
    """
    Export insights to Excel with formatting
    """
    try:
        # Get insights
        insights_result = list_insights(
            category=category,
            status=status,
            min_confidence=min_confidence,
            limit=limit,
        )
        
        insights = insights_result.get("insights", []) if isinstance(insights_result, dict) else []
        
        if not insights:
            raise HTTPException(status_code=404, detail="No data to export")
        
        # Prepare data (same as CSV)
        export_data = []
        for insight in insights:
            row = {
                "ID": insight.get("id", ""),
                "Title": insight.get("title", ""),
                "Category": insight.get("category", ""),
                "Confidence": insight.get("confidence_score", 0),
                "Status": insight.get("status", ""),
                "Created At": insight.get("created_at", ""),
                "Summary": insight.get("summary", "")[:200],
            }
            
            priority = insight.get("priority", {})
            if priority:
                row["Urgency"] = priority.get("urgency", "")
                row["Priority"] = priority.get("priority", "")
            
            evidence = insight.get("evidence", {})
            if evidence:
                supporting_cases = evidence.get("supporting_cases", [])
                row["Supporting Cases"] = len(supporting_cases)
            
            export_data.append(row)
        
        # Create DataFrame
        df = pd.DataFrame(export_data)
        
        # Anonymize if requested
        if anonymize and not include_pii:
            pii_columns = ["Patient Name", "Patient ID", "Email", "Phone"]
            df = df.drop(columns=[col for col in pii_columns if col in df.columns], errors="ignore")
        
        # Create Excel file
        excel_buffer = BytesIO()
        with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Insights')
            
            # Get workbook and worksheet for formatting
            workbook = writer.book
            worksheet = writer.sheets['Insights']
            
            # Auto-adjust column widths
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                worksheet.column_dimensions[column_letter].width = adjusted_width
        
        excel_buffer.seek(0)
        
        return Response(
            content=excel_buffer.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f'attachment; filename="insights_export_{pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")}.xlsx"'
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

@router.get("/export/json")
async def export_json(
    category: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    min_confidence: Optional[float] = Query(None),
    limit: int = Query(1000, ge=1, le=10000),
):
    """
    Export insights to JSON
    """
    try:
        insights_result = list_insights(
            category=category,
            status=status,
            min_confidence=min_confidence,
            limit=limit,
        )
        
        return Response(
            content=json.dumps(insights_result, indent=2, default=str),
            media_type="application/json",
            headers={
                "Content-Disposition": f'attachment; filename="insights_export_{pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")}.json"'
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")


