"""
Data management service - handles file upload, parsing, PII redaction
Enhanced with optional text preprocessing
"""
import pandas as pd
import uuid
from io import BytesIO
from backend.services.pii_service import redact_pii
from backend.services.embedding_service import generate_and_store_embeddings
from backend.config import config
from backend.services.text_preprocessing import (
    normalize_text,
    combine_text_with_metadata,
    preprocess_inquiry_text
)

async def process_uploaded_file(file_contents: bytes, filename: str) -> dict:
    """
    Process uploaded CSV/Excel file
    """
    dataset_id = str(uuid.uuid4())
    
    # Parse file
    if filename.endswith('.csv'):
        df = pd.read_csv(BytesIO(file_contents))
    elif filename.endswith(('.xlsx', '.xls')):
        df = pd.read_excel(BytesIO(file_contents))
    else:
        raise ValueError("Unsupported file type")
    
    # Validate schema - handle both formats (with space and underscore)
    required_cols = {
        "Description": ["Description"],
        "Trade_Name": ["Trade_Name", "Trade Name"],
        "Country": ["Country"],
        "Case_Created_On": ["Case_Created_On", "Case Created On"],
        "Reporter_Type": ["Reporter_Type", "Reporter Type"]
    }
    
    column_mapping = {}
    missing_columns = []
    
    for required_name, possible_names in required_cols.items():
        found = False
        for possible_name in possible_names:
            if possible_name in df.columns:
                column_mapping[required_name] = possible_name
                found = True
                break
        if not found:
            missing_columns.append(required_name)
    
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}. Available columns: {list(df.columns)}")
    
    # Process each row
    pii_redactions = 0
    inquiries = []
    
    # Use column mapping for flexible column names
    desc_col = column_mapping['Description']
    trade_col = column_mapping['Trade_Name']
    country_col = column_mapping['Country']
    date_col = column_mapping['Case_Created_On']
    reporter_col = column_mapping['Reporter_Type']
    
    # Clean data: remove duplicates and nulls
    df_clean = df.drop_duplicates().dropna(subset=[desc_col])
    
    for idx, row in df_clean.iterrows():
        # Redact PII
        original_description = str(row[desc_col])
        redacted_description, redactions = redact_pii(original_description)
        if redactions > 0:
            pii_redactions += redactions
        
        # Optional: Normalize text (basic cleaning)
        normalized_description = normalize_text(redacted_description)
        
        # Optional: Combine with metadata for better semantic search
        # This helps embeddings capture product/country context
        # Set combine_metadata=True to enable
        combine_metadata = getattr(config, 'COMBINE_METADATA_IN_TEXT', False)
        
        if combine_metadata:
            final_description = combine_text_with_metadata(
                normalized_description,
                trade_name=str(row[trade_col]) if pd.notna(row[trade_col]) else "",
                country=str(row[country_col]) if pd.notna(row[country_col]) else "",
                reporter_type=str(row[reporter_col]) if pd.notna(row[reporter_col]) else "",
                date=str(row[date_col]) if pd.notna(row[date_col]) else ""
            )
        else:
            final_description = normalized_description
        
        # Convert date
        try:
            case_date = pd.to_datetime(row[date_col])
        except:
            case_date = pd.NaT
        
        inquiry = {
            'id': str(uuid.uuid4()),
            'description': final_description,  # Use preprocessed text
            'trade_name': str(row[trade_col]) if pd.notna(row[trade_col]) else "",
            'country': str(row[country_col]) if pd.notna(row[country_col]) else "",
            'case_created_on': case_date,
            'reporter_type': str(row[reporter_col]) if pd.notna(row[reporter_col]) else "",
            'dataset_id': dataset_id
        }
        inquiries.append(inquiry)
    
    # Generate embeddings and store
    await generate_and_store_embeddings(inquiries)
    
    return {
        "dataset_id": dataset_id,
        "records_processed": len(inquiries),
        "pii_redactions": pii_redactions,
        "original_rows": len(df),
        "cleaned_rows": len(df_clean),
        "duplicates_removed": len(df) - len(df_clean)
    }

