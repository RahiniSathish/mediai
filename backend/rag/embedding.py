"""
Embedding service - Azure OpenAI embedding generation
"""
import logging
from typing import List
import numpy as np
from backend.core.config import config
import openai

logger = logging.getLogger(__name__)

# Global state
AZURE_EMBEDDING_CLIENT = None
model_dimension = 3072  # text-embedding-3-large dimension


def _get_azure_embedding_client():
    """Get or initialize Azure OpenAI embedding client"""
    global AZURE_EMBEDDING_CLIENT
    
    if AZURE_EMBEDDING_CLIENT:
        return AZURE_EMBEDDING_CLIENT
    
    if not config.use_azure_embeddings:
        logger.warning("Azure OpenAI embeddings not configured")
        return None
    
    try:
        AZURE_EMBEDDING_CLIENT = openai.AzureOpenAI(
            api_key=config.AZURE_EMBEDDING_API_KEY,
            api_version=config.AZURE_EMBEDDING_API_VERSION,
            azure_endpoint=config.AZURE_EMBEDDING_ENDPOINT
        )
        logger.info("✅ Initialized Azure OpenAI embedding client")
        return AZURE_EMBEDDING_CLIENT
    except Exception as e:
        logger.error(f"Failed to initialize Azure OpenAI embedding client: {e}")
        return None


async def generate_embeddings(texts: List[str]) -> np.ndarray:
    """Generate embeddings using Azure OpenAI"""
    client = _get_azure_embedding_client()
    if not client:
        raise ValueError("Azure OpenAI embedding client not available")
    
    try:
        # Azure OpenAI embeddings API
        response = client.embeddings.create(
            model=config.AZURE_EMBEDDING_DEPLOYMENT_NAME,
            input=texts
        )
        
        # Extract embeddings from response
        embeddings = [item.embedding for item in response.data]
        return np.array(embeddings)
    except Exception as e:
        logger.error(f"Embedding generation failed: {e}")
        raise


# Initialize Azure OpenAI embedding client on module load
if config.use_azure_embeddings:
    _get_azure_embedding_client()

