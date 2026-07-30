"""
Data Models / Schemas

These are the data contracts for our API - like DTOs in traditional REST apps.

In Java/Kotlin, these would be:
- Request/Response DTOs
- Entity classes
- API contracts

Here, we use Pydantic because:
1. Automatic validation at API boundaries
2. JSON serialization/deserialization
3. Type hints for IDE support
4. Clear documentation (self-documenting code)

For SDETs: Think of these as the JSON Schema for API contracts.
"""

from typing import List, Optional
from pydantic import BaseModel, Field


class DocumentUploadResponse(BaseModel):
    """
    Response after successful PDF upload.

    Analogy: Like a receipt after uploading a file to a service.

    Traditional API equivalent:
    - HTTP 201 Created response body
    - Response DTO in Java
    """

    document_id: str = Field(..., description="Unique identifier for the uploaded document")
    filename: str = Field(..., description="Original filename")
    page_count: int = Field(..., description="Number of pages in PDF")
    chunk_count: int = Field(..., description="Number of text chunks created")
    status: str = Field(
        default="indexed",
        description="Current status: 'indexed' = ready to query, 'processing' = still indexing"
    )


class PageContent(BaseModel):
    """
    Represents a single page's extracted text.

    Used internally by the PDF service, not exposed directly to clients.
    """

    page_number: int = Field(..., description="1-based page number")
    text: str = Field(..., description="Extracted text content")


class ChunkInfo(BaseModel):
    """
    A chunk of text extracted from the document.

    IMPORTANT CONCEPT: CHUNKING
    ============================
    Why do we split documents into chunks?

    Real-world analogy: If you need to find a specific recipe in a cookbook,
    you'd tear out individual pages rather than keeping the whole book.

    Technical reasons:
    1. LLM context windows are limited (e.g., 128k tokens max)
    2. Smaller chunks = more precise retrieval
    3. Each chunk gets its own embedding vector
    4. We can cite specific sections in responses

    How chunks work:
    - Document text → Split into ~500 character pieces
    - Each piece becomes a "chunk" with its own ID
    - Each chunk gets embedded into a vector
    - Vectors stored in ChromaDB for similarity search
    """

    chunk_id: str = Field(..., description="Unique chunk identifier")
    text: str = Field(..., description="The actual text content")
    page_number: int = Field(..., description="Source page number")
    chunk_index: int = Field(..., description="Position in document sequence")


class QueryRequest(BaseModel):
    """
    User's question about the document.

    This is the input for the RAG query pipeline.
    """

    question: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="The user's question about the document"
    )
    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Number of relevant chunks to retrieve"
    )


class RetrievedChunk(BaseModel):
    """
    A chunk returned from vector similarity search.

    IMPORTANT CONCEPT: SIMILARITY SEARCH
    ====================================
    Unlike SQL WHERE text LIKE '%keyword%', we find chunks by MEANING.

    Real-world analogy: Finding a song by humming the tune, not knowing the title.

    How it works:
    1. User question → Convert to embedding vector
    2. Compare question vector to all chunk vectors
    3. Return chunks with highest similarity scores

    Similarity metrics:
    - Cosine similarity: Measures angle between vectors (0-1, higher = more similar)
    - Euclidean distance: Straight-line distance between vectors (lower = more similar)
    """

    chunk_id: str = Field(..., description="Unique chunk identifier")
    text: str = Field(..., description="The text content")
    page_number: int = Field(..., description="Source page number")
    similarity_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Similarity score (0-1, higher = more relevant)"
    )


class Citation(BaseModel):
    """
    A citation in the LLM response.

    Points to a specific chunk that was used to generate the answer.
    """

    chunk_id: str = Field(..., description="Reference to source chunk")
    page_number: int = Field(..., description="Page number in original document")
    text_preview: str = Field(
        ...,
        max_length=203,
        description="First 200 characters of the cited text + '...' if truncated"
    )


class AnswerResponse(BaseModel):
    """
    Final response to user's question.

    Contains:
    - The answer text (grounded in retrieved context)
    - Citations pointing to source chunks
    - The raw retrieved chunks for transparency
    """

    answer: str = Field(..., description="The LLM's answer, grounded in retrieved context")
    citations: List[Citation] = Field(
        default_factory=list,
        description="Citations to source chunks used in answer"
    )
    sources: List[RetrievedChunk] = Field(
        default_factory=list,
        description="All retrieved chunks with similarity scores"
    )


class ErrorResponse(BaseModel):
    """
    Standard error response.

    Like error responses in any REST API, but with AI-specific error codes.
    """

    error: str = Field(..., description="Error code (e.g., 'invalid_file', 'document_not_found')")
    message: str = Field(..., description="Human-readable error message")
    details: Optional[dict] = Field(default=None, description="Additional error context")


class DocumentStatus(BaseModel):
    """
    Status of a document in the system.
    """

    document_id: str = Field(..., description="Document identifier")
    filename: str = Field(..., description="Original filename")
    status: str = Field(..., description="'processing', 'indexed', or 'error'")
    page_count: Optional[int] = Field(None, description="Number of pages")
    chunk_count: Optional[int] = Field(None, description="Number of chunks")
    error_message: Optional[str] = Field(None, description="Error if status is 'error'")
