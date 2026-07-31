"""
AI Document Assistant - Configuration Module

This module manages all configuration settings for the application.
Think of it as the "settings.py" or "config.yaml" equivalent for this AI app.

In traditional REST APIs, config often includes:
- Database connection strings
- API keys
- Feature flags

In AI applications, we add:
- LLM model names
- Embedding dimensions
- Vector database settings
- Token limits
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings:
    """
    Central configuration for the entire application.

    Why a class instead of globals?
    - Easier to test (can instantiate with different values)
    - IDE autocompletion
    - Documents what settings exist
    """

    # Base paths
    BASE_DIR = Path(__file__).resolve().parent.parent.parent
    DATA_DIR = BASE_DIR / "data"
    UPLOADS_DIR = DATA_DIR / "uploads"
    CHROMADB_DIR = DATA_DIR / "chromadb"

    # Ensure directories exist
    DATA_DIR.mkdir(exist_ok=True)
    UPLOADS_DIR.mkdir(exist_ok=True)
    CHROMADB_DIR.mkdir(exist_ok=True)

    # Azure OpenAI Configuration
    AZURE_OPENAI_API_KEY: str = os.getenv("AZURE_OPENAI_API_KEY", "")
    AZURE_OPENAI_ENDPOINT: str = os.getenv("AZURE_OPENAI_ENDPOINT", "")
    AZURE_OPENAI_API_VERSION: str = os.getenv("AZURE_OPENAI_API_VERSION", "2025-01-01-preview")

    # Chat deployment (for LLM responses)
    AZURE_OPENAI_CHAT_DEPLOYMENT: str = os.getenv(
        "AZURE_OPENAI_CHAT_DEPLOYMENT", "gpt-5-mini"
    )

    # Embedding deployment (for text vectorization)
    AZURE_OPENAI_EMBEDDING_DEPLOYMENT: str = os.getenv(
        "AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-3-small"
    )

    # Embedding settings
    # IMPORTANT: This is your first AI concept!
    # EMBEDDING_DIMENSIONS: How many numbers in each vector
    # Higher = more nuance, but more memory/storage
    # text-embedding-3-small: 1536 dimensions (or 512 if we truncate)
    EMBEDDING_DIMENSIONS: int = 512  # Truncated for performance

    # Chunking settings
    # IMPORTANT: Another AI concept - CHUNKING
    # Why chunk? LLM context windows are limited (e.g., 128k tokens)
    # We split documents into small pieces that fit in the context
    CHUNK_SIZE: int = 500  # Characters per chunk
    CHUNK_OVERLAP: int = 50  # Overlap between chunks to preserve context

    # Retrieval settings
    TOP_K_RESULTS: int = 5  # How many chunks to retrieve for each query

    # LLM settings
    LLM_TEMPERATURE: float = 0.1  # Slightly deterministic
    LLM_MAX_TOKENS: int = 1000  # Maximum response length

    # File upload settings
    MAX_FILE_SIZE_MB: int = 10
    ALLOWED_CONTENT_TYPES: list = ["application/pdf"]

    # Server settings
    HOST: str = "0.0.0.0"
    PORT: int = 8000


# Single instance for the entire app
settings = Settings()
