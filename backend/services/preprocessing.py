"""
Text preprocessing utilities for medical inquiry data
"""
import re
from typing import Optional
from backend.core.config import config


def normalize_text(text: str) -> str:
    """
    Normalize text for better embedding quality
    
    Applies:
    - Lowercase conversion (if enabled)
    - URL cleaning
    - Extra whitespace removal
    - Basic punctuation normalization
    """
    if not text:
        return ""
    
    normalized = str(text)
    
    # Apply normalization based on config
    if getattr(config, 'NORMALIZE_TEXT', True):
        # Convert to lowercase
        normalized = normalized.lower()
        
        # Remove URLs
        url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        normalized = re.sub(url_pattern, '[URL]', normalized)
        
        # Remove email patterns (should already be redacted, but just in case)
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        normalized = re.sub(email_pattern, '[EMAIL]', normalized)
        
        # Normalize whitespace
        normalized = re.sub(r'\s+', ' ', normalized)
        normalized = normalized.strip()
    
    # Optional lemmatization (disabled by default as it may reduce semantic meaning)
    if getattr(config, 'LEMMATIZE_TEXT', False):
        try:
            import nltk
            from nltk.stem import WordNetLemmatizer
            lemmatizer = WordNetLemmatizer()
            words = normalized.split()
            normalized = ' '.join([lemmatizer.lemmatize(word) for word in words])
        except ImportError:
            # NLTK not available, skip lemmatization
            pass
    
    return normalized


def combine_text_with_metadata(
    text: str,
    trade_name: str = "",
    country: str = "",
    reporter_type: str = "",
    date: str = ""
) -> str:
    """
    Combine text with metadata for better semantic search
    
    This helps embeddings capture product/country context even when
    the description doesn't explicitly mention these details.
    
    Args:
        text: Original inquiry description
        trade_name: Product trade name
        country: Country name
        reporter_type: Type of reporter (e.g., "Healthcare Professional")
        date: Case creation date
    
    Returns:
        Combined text with metadata context
    """
    parts = [text]
    
    if trade_name:
        parts.append(f"Product: {trade_name}")
    
    if country:
        parts.append(f"Country: {country}")
    
    if reporter_type:
        parts.append(f"Reporter: {reporter_type}")
    
    if date:
        parts.append(f"Date: {date}")
    
    return " | ".join(parts)


def preprocess_inquiry_text(
    text: str,
    trade_name: Optional[str] = None,
    country: Optional[str] = None,
    reporter_type: Optional[str] = None,
    date: Optional[str] = None
) -> str:
    """
    Complete preprocessing pipeline for inquiry text
    
    Applies normalization and optionally combines with metadata
    
    Args:
        text: Original inquiry description
        trade_name: Optional product trade name
        country: Optional country name
        reporter_type: Optional reporter type
        date: Optional case date
    
    Returns:
        Preprocessed text ready for embedding
    """
    # Normalize text
    normalized = normalize_text(text)
    
    # Optionally combine with metadata
    combine_metadata = getattr(config, 'COMBINE_METADATA_IN_TEXT', False)
    
    if combine_metadata and (trade_name or country or reporter_type or date):
        return combine_text_with_metadata(
            normalized,
            trade_name=trade_name or "",
            country=country or "",
            reporter_type=reporter_type or "",
            date=date or ""
        )
    
    return normalized

