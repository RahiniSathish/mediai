"""
File upload routes
"""
from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import List
import uuid
from backend.services.data_management import process_uploaded_file
from backend.config import config

router = APIRouter()

@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    Upload and process CSV/Excel file
    """
    # Validate file type
    if not any(file.filename.endswith(ext) for ext in config.ALLOWED_EXTENSIONS):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(config.ALLOWED_EXTENSIONS)}"
        )
    
    # Validate file size
    contents = await file.read()
    if len(contents) > config.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Max size: {config.MAX_FILE_SIZE / 1024 / 1024}MB"
        )
    
    try:
        # Process file
        result = await process_uploaded_file(contents, file.filename)
        return {
            "status": "success",
            "dataset_id": result["dataset_id"],
            "records_processed": result["records_processed"],
            "pii_redactions": result["pii_redactions"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")

@router.get("/upload/history")
async def get_upload_history():
    """
    Get upload history (simplified - just return empty for now)
    """
    return {"uploads": []}

