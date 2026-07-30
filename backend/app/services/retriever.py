"""
Retriever Service

This service orchestrates the retrieval of relevant document chunks
for a user query using semantic similarity search.

IMPORTANT CONCEPT: RETRIEVAL IN RAG
===================================
Retrieval is the "R" in RAG (Retrieval-Augmented Generation).

The RAG pipeline:
┌─────────────────────────────────────────────────────────────┐
│  1. RETRIEVAL: Find relevant chunks                        │
│     Query → Embedding → Vector Search → Top-k chunks       │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│  2. AUGMENTATION: Add context to prompt                    │
│     System Prompt + Chunks + Question = Full Prompt        │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│  3. GENERATION: LLM produces answer                        │
│     LLM(Prompt) → Answer with citations                    │
└─────────────────────────────────────────────────────────────┘

WHY IS RETRIEVAL IMPORTANT?
===========================
1. Reduces Hallucinations:
   - Without retrieval: LLM might make up facts
   - With retrieval: LLM only uses provided context

2. Grounds Responses:
   - Answers are based on actual documents
   - Users can verify claims

3. Enables Citations:
   - We know exactly which chunks were used
   - Users can fact-check

REAL-WORLD ANALOGY:
Think of being a student answering a question about a textbook:
1. You READ the relevant textbook chapter (retrieval)
2. You FORM your answer based on what you read (generation)
3. You CITE the pages you referenced (citations)

Without reading first (no retrieval):
- You'd answer from memory (might be wrong/hallucinate)

For SDETs: Retrieval is like the "SELECT * WHERE" in SQL,
but instead of exact matches, we find "semantically similar" content.
"""

import logging
from typing import List, Optional

from app.models.schemas import RetrievedChunk, ChunkInfo
from app.services.vector_store import VectorStore

logger = logging.getLogger(__name__)


class Retriever:
    """
    Retrieves relevant document chunks for user queries.

    This service acts as the bridge between:
    - The user's question (in natural language)
    - The vector store (contains document embeddings)
    - The LLM service (needs context to answer)

    Design decisions:
    - No embedding logic here (delegated to VectorStore)
    - Can filter by document_id for document-specific queries
    - Returns chunks sorted by relevance
    """

    def __init__(self, vector_store: VectorStore):
        """
        Initialize retriever with vector store dependency.

        This is dependency injection - we pass in the VectorStore
        rather than creating it here. This makes testing easier
        (we can mock VectorStore).
        """
        self.vector_store = vector_store

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        document_id: Optional[str] = None,
        min_similarity: float = 0.0,
    ) -> List[RetrievedChunk]:
        """
        Retrieve the most relevant chunks for a query.

        IMPORTANT CONCEPT: HOW RETRIEVAL WORKS
        =======================================
        The retrieval process:

        1. User asks: "Who founded Amazon?"

        2. Embed the query:
           "Who founded Amazon?"
           → [0.82, 0.35, -0.08, ...] (embedding vector)

        3. Search vector store:
           - ChromaDB compares query vector to all chunk vectors
           - Uses HNSW algorithm for fast approximate nearest neighbor
           - Returns top-k most similar chunks

        4. Filter by minimum similarity:
           - Ignore chunks below relevance threshold
           - Prevents low-quality context

        5. Return results:
           [
             RetrievedChunk(text="Jeff Bezos founded Amazon", similarity=0.94),
             RetrievedChunk(text="Amazon was created by Jeff Bezos", similarity=0.91),
             ...
           ]

        RETRIEVAL STRATEGIES (beyond simple top-k):
        - MMR (Maximum Marginal Relevance): Diversifies results
        - Hybrid search: Combines keyword + semantic search
        - Reranking: Post-process results with a second model

        For this learning project, we use simple top-k.

        Args:
            query: User's question in natural language
            top_k: Number of chunks to retrieve
            document_id: Optional filter for specific document
            min_similarity: Minimum similarity threshold (0-1)

        Returns:
            List of RetrievedChunk sorted by similarity score

        For SDETs - What could go wrong:
        - No chunks found → empty list (handle gracefully!)
        - Very short query → may have poor results
        - Query unrelated to documents → low-similarity results
        - All results below threshold → empty list
        """
        logger.info(
            f"Retrieving chunks for query: '{query[:50]}...' "
            f"(top_k={top_k}, min_similarity={min_similarity})"
        )

        # Perform similarity search
        chunks = self.vector_store.similarity_search(
            query=query,
            top_k=top_k * 2,  # Get more to filter
            document_id=document_id,
        )

        # Filter by minimum similarity
        if min_similarity > 0:
            chunks = [
                chunk for chunk in chunks
                if chunk.similarity_score >= min_similarity
            ]

        # Limit to top_k after filtering
        chunks = chunks[:top_k]

        if not chunks:
            logger.warning("No relevant chunks found for query")
        else:
            logger.info(
                f"Retrieved {len(chunks)} chunks "
                f"(top: {chunks[0].similarity_score:.2f})"
            )

        return chunks

    def retrieve_with_reranking(
        self,
        query: str,
        top_k: int = 5,
        document_id: Optional[str] = None,
    ) -> List[RetrievedChunk]:
        """
        Retrieve chunks with a simple reranking step.

        This demonstrates a more advanced retrieval pattern:
        1. Initial retrieval: Get top-k*2 candidates
        2. Simple reranking: Sort by similarity score
        3. Return top-k

        More advanced reranking could use:
        - Cross-encoder models (more accurate but slower)
        - BM25 (keyword matching) combined with semantic
        - Learning-to-rank models

        For this learning project, simple reranking is sufficient.
        """
        # Get more candidates than needed
        candidates = self.vector_store.similarity_search(
            query=query,
            top_k=top_k * 3,
            document_id=document_id,
        )

        # Sort by similarity score
        candidates.sort(key=lambda x: x.similarity_score, reverse=True)

        # Return top-k
        return candidates[:top_k]
