"""
Configuration management - Supports both OpenAI and Azure OpenAI
"""
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # OpenAI (standard)
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    
    # Azure OpenAI
    AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT", "")
    AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY", "")
    AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2023-05-15")
    AZURE_OPENAI_DEPLOYMENT_NAME = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "")
    
    # Azure Speech Services (optional)
    AZURE_SPEECH_KEY = os.getenv("AZURE_SPEECH_KEY", "")
    AZURE_SPEECH_REGION = os.getenv("AZURE_SPEECH_REGION", "")
    
    # Database
    DATABASE_URL = os.getenv("DATABASE_URL", "")
    CHROMA_DB_PATH = os.getenv("CHROMA_DB_PATH", "./chroma_db")
    
    # Application
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    
    # File upload settings
    MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
    ALLOWED_EXTENSIONS = [".csv", ".xlsx", ".xls"]
    
    # Text preprocessing options
    COMBINE_METADATA_IN_TEXT: bool = False  # Combine metadata into text for embedding
    NORMALIZE_TEXT: bool = True  # Apply text normalization (lowercase, clean URLs, etc.)
    LEMMATIZE_TEXT: bool = False  # Apply lemmatization (may reduce semantic meaning)
    
    # Determine which LLM provider to use
    @property
    def use_azure_openai(self):
        """Check if Azure OpenAI is configured"""
        return bool(self.AZURE_OPENAI_ENDPOINT and self.AZURE_OPENAI_API_KEY)
    
    @property
    def use_openai(self):
        """Check if standard OpenAI is configured"""
        return bool(self.OPENAI_API_KEY)
    
    def get(self, key: str, default=None):
        """Get config value"""
        return getattr(self, key, default)

config = Config()
