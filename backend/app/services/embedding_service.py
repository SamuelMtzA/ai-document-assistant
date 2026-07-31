"""
Embedding Service

This service converts text into NUMERICAL VECTORS (lists of numbers).

IMPORTANT CONCEPT: WHAT ARE EMBEDDINGS?
=======================================
Embeddings are dense vector representations of text where:
- Similar texts have SIMILAR vectors
- Dissimilar texts have DIFFERENT vectors

REAL-WORLD ANALOGIES:

1. GPS Coordinates:
   - "Amazon" → [47.6062, -122.3321] (Seattle coordinates)
   - "Jeff Bezos" → [47.6062, -122.3321] (Same city - related!)
   - The closer coordinates, the more related

2. Color Representation:
   - "Red" → [255, 0, 0]
   - "Crimson" → [220, 20, 60] (Similar to red!)
   - "Blue" → [0, 0, 255] (Different from red!)
   - Text embeddings work similarly in 384-1536 dimensions

3. Taste Profile:
   - Coffee: [bitter: 0.9, sweet: 0.1, acidic: 0.6]
   - Tea: [bitter: 0.3, sweet: 0.2, acidic: 0.5]
   - These taste profiles are similar - both are caffeinated beverages

WHY DO WE NEED EMBEDDINGS?
==========================
Traditional search: "Find documents containing EXACTLY these words"
- User types "Jeff Bezos company"
- SQL: WHERE text LIKE '%Jeff%' AND text LIKE '%Bezos%'
- Problem: Misses documents that say "Amazon's founder"

Semantic search: "Find documents with SIMILAR MEANING"
- User types "Jeff Bezos company"
- Query embedding: [0.82, 0.35, -0.08, ...]
- ChromaDB finds vectors closest to query
- Returns: "Amazon was founded by Jeff Bezos" ✓

HOW ARE EMBEDDINGS CREATED?
============================
Deep learning models (like text-embedding-3-small) are trained on billions
of text pairs to learn which texts are semantically similar.

The model learns to map:
- "Who founded Amazon?" → similar to → "Amazon founder"
- "Buy now" → similar to → "Purchase"
- "Happy" → opposite to → "Sad"

For SDETs: Think of embeddings as a sophisticated "fuzzy match" for text.
"""

import logging
from typing import List
from openai import AzureOpenAI

from app.config import settings

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Service for generating text embeddings using Azure OpenAI.

    Embeddings are the foundation of semantic search.
    They convert human-readable text into numerical vectors
    that computers can compare for similarity.

    Design decisions:
    - Singleton client: Reuse connection for efficiency
    - Batch support: Process multiple texts in one API call
    - Dimension control: Allow truncating for performance
    """

    def __init__(self):
        """
        Initialize the Azure OpenAI client for embeddings.

        Note: We use Azure OpenAI (not regular OpenAI) because:
        1. Azure provides enterprise security/compliance
        2. We can use our own deployment (like gpt-4o-mini)
        3. Better integration with other Azure services
        """
        self.client = AzureOpenAI(
            api_key=settings.AZURE_OPENAI_API_KEY,
            api_version=settings.AZURE_OPENAI_API_VERSION,
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
        )
        self.embedding_deployment = settings.AZURE_OPENAI_EMBEDDING_DEPLOYMENT
        self.dimensions = settings.EMBEDDING_DIMENSIONS

        logger.info(f"Initialized EmbeddingService with deployment: {self.embedding_deployment}")

    def embed_text(self, text: str) -> List[float]:
        """
        Convert a single text into an embedding vector.

        IMPORTANT CONCEPT: VECTOR REPRESENTATION
        =========================================
        The output is a list of ~512-1536 numbers (depending on model).

        Example (simplified to 4 dimensions):
        Input: "Who founded Amazon?"
        Output: [0.82, 0.35, -0.08, 0.12]  # This is the "semantic fingerprint"

        Input: "Jeff Bezos started Amazon"
        Output: [0.79, 0.38, -0.05, 0.15]  # Very similar! Same topic!

        Input: "How to cook pasta"
        Output: [-0.21, 0.45, 0.67, -0.33]  # Very different! Different topic!

        The SIMILARITY between vectors is measured using:
        - Cosine similarity: Angle between vectors (0-1, higher = more similar)
        - Euclidean distance: Straight-line distance (lower = more similar)

        Args:
            text: The text to embed (e.g., user question or document chunk)

        Returns:
            List of floats representing the embedding vector

        For SDETs - What could go wrong:
        - Empty text → API error
        - Text too long → automatic truncation
        - Non-text input → type error
        - API key invalid → 401 error
        """
        try:
            response = self.client.embeddings.create(
                input=text,
                model=self.embedding_deployment,
                dimensions=self.dimensions,
            )

            embedding = response.data[0].embedding
            logger.debug(f"Generated embedding with {len(embedding)} dimensions")
            return embedding

        except Exception as e:
            logger.error(f"Error generating embedding: {str(e)}")
            raise EmbeddingError(f"Failed to generate embedding: {str(e)}") from e

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Convert multiple texts into embedding vectors.

        IMPORTANT CONCEPT: BATCH PROCESSING
        ====================================
        Why batch? Efficiency!

        Sending 100 texts one-by-one:
        - 100 API calls
        - 100 * latency = slow
        - Expensive in network overhead

        Sending 100 texts in batch:
        - 1 API call
        - Much faster
        - More cost-effective (Azure pricing often has bulk discounts)

        However, there are limits:
        - Max batch size: ~1000 texts per request
        - Max tokens per request: ~8k tokens
        - Large batches may hit rate limits

        For our use case:
        - Documents: 10-100 chunks per PDF (small batch)
        - Query: Single question (no batching needed)

        Args:
            texts: List of texts to embed

        Returns:
            List of embedding vectors (one per input text)

        For SDETs - What could go wrong:
        - Empty list → returns empty list
        - Very large batch → may timeout
        - Mixed lengths → all get same dimension
        """
        if not texts:
            return []

        try:
            response = self.client.embeddings.create(
                input=texts,
                model=self.embedding_deployment,
                dimensions=self.dimensions,
            )

            embeddings = [item.embedding for item in response.data]
            logger.debug(f"Generated {len(embeddings)} embeddings in batch")
            return embeddings

        except Exception as e:
            logger.error(f"Error generating batch embeddings: {str(e)}")
            raise EmbeddingError(
                f"Failed to generate batch embeddings: {str(e)}"
            ) from e


class EmbeddingError(Exception):
    """
    Custom exception for embedding generation errors.

    In Java: extends RuntimeException
    In Python: just extends Exception
    """
    pass
