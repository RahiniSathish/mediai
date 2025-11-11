"""
Enhanced text preprocessing service for medical inquiries
Handles text normalization, optional lemmatization, and metadata combination
"""
import re
import pandas as pd
from typing import Optional, Dict, Any

# Optional imports for advanced preprocessing
try:
    import spacy
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False

try:
    from langdetect import detect, DetectorFactory
    LANGDETECT_AVAILABLE = True
    DetectorFactory.seed = 0
except ImportError:
    LANGDETECT_AVAILABLE = False

def normalize_text(text: str) -> str:
    """
    Clean and normalize text:
    - Lowercase
    - Remove URLs
    - Remove excessive whitespace
    - Remove special characters (keep medical terms)
    - Remove standalone long numbers
    """
    if not text or (isinstance(text, float) and pd.isna(text)):
        return ""
    
    text = str(text)
    
    # Lowercase
    text = text.lower()
    
    # Remove URLs
    text = re.sub(r"http\S+|www\S+", "", text)
    
    # Normalize whitespace
    text = re.sub(r"\s+", " ", text)
    
    # Remove standalone long numbers (but keep dates and short numbers)
    text = re.sub(r"\b\d{5,}\b", "", text)
    
    # Keep medical characters: letters, numbers, common punctuation, accented chars
    text = re.sub(r"[^a-zA-ZÀ-ÿ0-9\s.,;:!?()-]", "", text)
    
    return text.strip()

def detect_language_safe(text: str) -> str:
    """
    Detect language of text (optional, for analytics)
    Returns language code or 'unknown'
    """
    if not LANGDETECT_AVAILABLE or not text:
        return "unknown"
    
    try:
        return detect(text)
    except:
        return "unknown"

def lemmatize_text(text: str, language: str = "en") -> str:
    """
    Lemmatize text and remove stopwords (optional)
    Note: This may reduce semantic meaning, use with caution
    """
    if not SPACY_AVAILABLE or not text:
        return text
    
    try:
        # Load appropriate spaCy model
        if language == "de":
            try:
                nlp = spacy.load("de_core_news_sm")
            except:
                nlp = spacy.load("en_core_web_sm")  # Fallback
        elif language == "es":
            try:
                nlp = spacy.load("es_core_news_sm")
            except:
                nlp = spacy.load("en_core_web_sm")  # Fallback
        else:
            nlp = spacy.load("en_core_web_sm")
        
        doc = nlp(text)
        # Lemmatize and remove stopwords
        lemmatized = " ".join([
            token.lemma_ for token in doc 
            if not token.is_stop and not token.is_punct
        ])
        return lemmatized
    except Exception as e:
        print(f"Warning: Lemmatization failed: {e}")
        return text

def combine_text_with_metadata(
    description: str,
    trade_name: str = "",
    country: str = "",
    reporter_type: str = "",
    date: str = ""
) -> str:
    """
    Combine cleaned description with metadata for better semantic search
    This helps embeddings capture product/country context
    """
    parts = [description]
    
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
    description: str,
    trade_name: str = "",
    country: str = "",
    reporter_type: str = "",
    date: str = "",
    normalize: bool = True,
    lemmatize: bool = False,
    combine_metadata: bool = False,
    detect_lang: bool = False
) -> Dict[str, Any]:
    """
    Comprehensive text preprocessing for a single inquiry
    
    Args:
        description: Original inquiry description
        trade_name: Product name
        country: Country
        reporter_type: Reporter type
        date: Case date
        normalize: Apply text normalization
        lemmatize: Apply lemmatization (may reduce semantic meaning)
        combine_metadata: Combine metadata into text for embedding
        detect_lang: Detect language (for analytics)
    
    Returns:
        Dictionary with processed text and metadata
    """
    result = {
        "original_text": description,
        "normalized_text": description,
        "final_text": description,
        "language": "unknown"
    }
    
    # Step 1: Normalize text
    if normalize:
        result["normalized_text"] = normalize_text(description)
    else:
        result["normalized_text"] = description
    
    # Step 2: Detect language (optional, for analytics)
    if detect_lang:
        result["language"] = detect_language_safe(result["normalized_text"])
    
    # Step 3: Lemmatize (optional - may reduce semantic meaning)
    if lemmatize:
        result["lemmatized_text"] = lemmatize_text(
            result["normalized_text"],
            result["language"]
        )
        final_text = result["lemmatized_text"]
    else:
        final_text = result["normalized_text"]
    
    # Step 4: Combine with metadata (optional - helps semantic search)
    if combine_metadata:
        result["final_text"] = combine_text_with_metadata(
            final_text,
            trade_name,
            country,
            reporter_type,
            date
        )
    else:
        result["final_text"] = final_text
    
    return result

