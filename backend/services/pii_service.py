"""
PII detection and redaction service
"""
import re
import pandas as pd

# Try to import Presidio, but make it optional
try:
    from presidio_analyzer import AnalyzerEngine
    from presidio_anonymizer import AnonymizerEngine
    analyzer = AnalyzerEngine()
    anonymizer = AnonymizerEngine()
    PRESIDIO_AVAILABLE = True
except ImportError:
    PRESIDIO_AVAILABLE = False
    analyzer = None
    anonymizer = None

def redact_pii(text: str) -> tuple[str, int]:
    """
    Detect and redact PII from text
    Returns: (redacted_text, number_of_redactions)
    """
    if not text or (isinstance(text, float) and pd.isna(text)):
        return str(text) if text else "", 0
    
    # If Presidio is not available, use simple regex-based detection
    if not PRESIDIO_AVAILABLE:
        return redact_pii_simple(text)
    
    # Analyze for PII using Presidio
    results = analyzer.analyze(text=text, language='en')
    
    # Also check for common patterns
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    phone_pattern = r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'
    
    email_matches = len(re.findall(email_pattern, text))
    phone_matches = len(re.findall(phone_pattern, text))
    
    # Anonymize
    if results:
        anonymized = anonymizer.anonymize(text=text, analyzer_results=results)
        redacted_text = anonymized.text
        redaction_count = len(results) + email_matches + phone_matches
    else:
        # Still redact emails and phones
        redacted_text = text
        if email_matches > 0:
            redacted_text = re.sub(email_pattern, '[EMAIL_REDACTED]', redacted_text)
        if phone_matches > 0:
            redacted_text = re.sub(phone_pattern, '[PHONE_REDACTED]', redacted_text)
        redaction_count = email_matches + phone_matches
    
    return redacted_text, redaction_count

def redact_pii_simple(text: str) -> tuple[str, int]:
    """
    Simple PII redaction using regex (fallback when Presidio not available)
    """
    redaction_count = 0
    
    # Email pattern
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    email_matches = len(re.findall(email_pattern, text))
    if email_matches > 0:
        text = re.sub(email_pattern, '[EMAIL_REDACTED]', text)
        redaction_count += email_matches
    
    # Phone pattern
    phone_pattern = r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'
    phone_matches = len(re.findall(phone_pattern, text))
    if phone_matches > 0:
        text = re.sub(phone_pattern, '[PHONE_REDACTED]', text)
        redaction_count += phone_matches
    
    return text, redaction_count

