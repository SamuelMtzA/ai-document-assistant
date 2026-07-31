"""
AI Document Assistant - Main FastAPI Application

This is the entry point for the backend API.

What is FastAPI?
- Python web framework like Express.js (Node) or Spring Boot (Java)
- Automatically generates OpenAPI/Swagger documentation
- Uses Pydantic for request/response validation
- Async support for high performance

What is Uvicorn?
- ASGI server (like Gunicorn for Flask/Django)
- Handles HTTP requests and routes them to FastAPI
- Supports hot reload for development

For SDETs: This is equivalent to a Spring Boot Application class or Express app.
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, UploadFile, File, Query, Security
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.models.schemas import (
    DocumentUploadResponse,
    QueryRequest,
    AnswerResponse,
    DocumentStatus,
    ErrorResponse,
)
from app.services.pdf_service import PDFService
from app.services.vector_store import VectorStore
from app.services.embedding_service import EmbeddingService
from app.services.retriever import Retriever
from app.services.prompt_builder import PromptBuilder
from app.services.llm_service import LLMService
from app.auth import verify_api_key_header

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifecycle manager for the application.

    Runs on:
    - Startup: Initialize services
    - Shutdown: Clean up resources

    Analogy: @PostConstruct and @PreDestroy in Java CDI
    """
    logger.info("Starting AI Document Assistant...")

    # Initialize services (lazy loading - created on first use)
    # In a production app, you might use dependency injection
    app.state.pdf_service = PDFService()
    app.state.embedding_service = EmbeddingService()
    app.state.vector_store = VectorStore(app.state.embedding_service)
    app.state.retriever = Retriever(app.state.vector_store)
    app.state.prompt_builder = PromptBuilder()
    app.state.llm_service = LLMService()

    logger.info("Services initialized successfully")

    yield  # Application runs here

    logger.info("Shutting down AI Document Assistant...")


# Create FastAPI application
app = FastAPI(
    title="AI Document Assistant",
    description="""
    A RAG (Retrieval-Augmented Generation) application that:
    1. Accepts PDF document uploads
    2. Indexes content for semantic search
    3. Answers user questions using retrieved context
    4. Provides citations for transparency

    ## Architecture

    ```
    PDF Upload → Text Extraction → Chunking → Embedding → Vector Storage
                                                              ↓
    User Question → Embedding → Similarity Search → Prompt + Context → LLM → Response
    ```
    """,
    version="1.0.0",
    lifespan=lifespan,
)

# Configure CORS (Cross-Origin Resource Sharing)
# This allows the React frontend to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """
    Simple health check endpoint.

    For SDETs: Use this to verify the API is running in automated tests.
    """
    return {"status": "healthy", "service": "ai-document-assistant"}


# Auth endpoint - generate API key
@app.post("/api/auth/key", tags=["Auth"])
async def create_api_key():
    """
    Generate a new API key for authentication.

    IMPORTANT CONCEPT: API KEY MANAGEMENT
    =====================================
    API keys should be:
    - Unique per client/application
    - Stored securely (hashed in database)
    - Rotated periodically
    - Revocable if compromised

    For SDETs: When testing authenticated endpoints:
    1. Call this endpoint to get a key
    2. Include key in X-API-Key header
    3. Use key for all subsequent requests

    Production would use:
    - User registration/login
    - OAuth2/JWT tokens
    - API key rotation policies
    """
    plain_key, _ = auth_service.create_api_key()
    return {
        "api_key": plain_key,
        "message": "Store this API key securely. It will not be shown again.",
        "header_name": "X-API-Key",
        "usage": "Include as header: X-API-Key: <your-api-key>",
    }


# Document upload endpoint
@app.post(
    "/api/documents/upload",
    response_model=DocumentUploadResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid file"},
        413: {"model": ErrorResponse, "description": "File too large"},
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        500: {"model": ErrorResponse, "description": "Processing error"},
    },
    tags=["Documents"],
)
async def upload_document(
    file: UploadFile = File(...),
    _api_key: str = Security(verify_api_key_header),
):
    """
    Upload and index a PDF document.

    This endpoint:
    1. Validates the uploaded file is a PDF
    2. Saves the file to disk
    3. Extracts text from each page
    4. Creates chunks of text
    5. Generates embeddings for each chunk
    6. Stores vectors in ChromaDB

    **Important AI Concepts demonstrated here:**

    1. **Ingestion Pipeline**: The process of preparing documents for search
    2. **Chunking**: Splitting text into manageable pieces
    3. **Embeddings**: Converting text to numerical vectors
    4. **Vector Storage**: Storing vectors for similarity search

    For SDETs - What to test:
    - Happy path: Valid PDF uploads successfully
    - Negative: Non-PDF files rejected
    - Negative: Large files rejected
    - Negative: Corrupted PDFs handled gracefully
    - Performance: Large PDFs don't timeout
    """
    logger.info(f"Received upload request: {file.filename}")

    # Validate content type
    if file.content_type not in settings.ALLOWED_CONTENT_TYPES:
        logger.warning(f"Invalid file type: {file.content_type}")
        raise HTTPException(
            status_code=400,
            detail={
                "error": "invalid_file_type",
                "message": f"File must be a PDF. Received: {file.content_type}",
            },
        )

    # Check file size
    contents = await file.read()
    file_size_mb = len(contents) / (1024 * 1024)

    if file_size_mb > settings.MAX_FILE_SIZE_MB:
        logger.warning(f"File too large: {file_size_mb:.2f}MB")
        raise HTTPException(
            status_code=413,
            detail={
                "error": "file_too_large",
                "message": f"File exceeds {settings.MAX_FILE_SIZE_MB}MB limit",
            },
        )

    # Reset file position after reading
    await file.seek(0)

    try:
        # Process document
        pdf_service: PDFService = app.state.pdf_service
        vector_store: VectorStore = app.state.vector_store

        # Extract text and create chunks
        pages = await pdf_service.extract_text(file.file, file.filename)
        chunks = pdf_service.create_chunks(pages)

        # Index in vector store
        document_id = await vector_store.add_document(
            chunks=chunks,
            filename=file.filename,
        )

        logger.info(
            f"Document indexed: {file.filename}, "
            f"{len(pages)} pages, {len(chunks)} chunks"
        )

        return DocumentUploadResponse(
            document_id=document_id,
            filename=file.filename,
            page_count=len(pages),
            chunk_count=len(chunks),
            status="indexed",
        )

    except Exception as e:
        logger.error(f"Error processing document: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": "processing_error",
                "message": f"Failed to process document: {str(e)}",
            },
        )


@app.post(
    "/api/documents/query",
    response_model=AnswerResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid request"},
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        404: {"model": ErrorResponse, "description": "No document indexed"},
        500: {"model": ErrorResponse, "description": "Query error"},
    },
    tags=["Documents"],
)
async def query_document(
    request: QueryRequest,
    _api_key: str = Security(verify_api_key_header),
):
    """
    Ask a question about the uploaded document.

    This is the core RAG (Retrieval-Augmented Generation) pipeline:

    1. **Retrieval**: Find relevant chunks using similarity search
    2. **Augmentation**: Add retrieved context to the prompt
    3. **Generation**: LLM generates answer using the context

    **Important AI Concepts demonstrated here:**

    1. **Semantic Search**: Finding relevant content by meaning, not keywords
    2. **Context Window**: The LLM's "working memory" - we fill it with retrieved chunks
    3. **Grounding**: Constraining the LLM to only use provided context (reduces hallucinations)
    4. **Citations**: Pointing to source material for transparency

    For SDETs - What to test:
    - Happy path: Question returns answer with citations
    - Negative: Question about unindexed topic returns "I don't know"
    - Performance: Response time under load
    - Quality: Answer actually matches retrieved context
    """
    logger.info(f"Received query: {request.question[:50]}...")

    try:
        retriever: Retriever = app.state.retriever
        prompt_builder: PromptBuilder = app.state.prompt_builder
        llm_service: LLMService = app.state.llm_service

        # Step 1: Retrieve relevant chunks
        retrieved_chunks = retriever.retrieve(
            query=request.question,
            top_k=request.top_k,
        )

        if not retrieved_chunks:
            logger.warning("No relevant chunks found for query")
            return AnswerResponse(
                answer="I couldn't find any relevant information in the document to answer your question.",
                citations=[],
                sources=[],
            )

        # Step 2: Build prompt with context
        prompt = prompt_builder.build(
            question=request.question,
            chunks=retrieved_chunks,
        )

        # Step 3: Generate answer
        answer = llm_service.generate(prompt)

        # Step 4: Format citations
        citations = prompt_builder.format_citations(retrieved_chunks)

        logger.info(f"Query answered with {len(citations)} citations")

        return AnswerResponse(
            answer=answer,
            citations=citations,
            sources=retrieved_chunks,
        )

    except Exception as e:
        logger.error(f"Error processing query: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": "query_error",
                "message": f"Failed to process query: {str(e)}",
            },
        )


@app.get(
    "/api/documents/{document_id}/status",
    response_model=DocumentStatus,
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        404: {"model": ErrorResponse, "description": "Document not found"},
    },
    tags=["Documents"],
)
async def get_document_status(
    document_id: str,
    _api_key: str = Security(verify_api_key_header),
):
    """
    Get the indexing status of a document.

    For SDETs: Use this to poll for completion after uploading.
    """
    try:
        vector_store: VectorStore = app.state.vector_store
        status = vector_store.get_document_status(document_id)

        if not status:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": "document_not_found",
                    "message": f"Document {document_id} not found",
                },
            )

        return status

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting document status: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": "status_error",
                "message": f"Failed to get document status: {str(e)}",
            },
        )


@app.delete(
    "/api/documents/{document_id}",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        404: {"model": ErrorResponse, "description": "Document not found"},
    },
    tags=["Documents"],
)
async def delete_document(
    document_id: str,
    _api_key: str = Security(verify_api_key_header),
):
    """
    Delete a document from the index.

    Removes all associated chunks and vectors from ChromaDB.
    """
    try:
        vector_store: VectorStore = app.state.vector_store
        deleted = vector_store.delete_document(document_id)

        if not deleted:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": "document_not_found",
                    "message": f"Document {document_id} not found",
                },
            )

        return {"message": f"Document {document_id} deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting document: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": "delete_error",
                "message": f"Failed to delete document: {str(e)}",
            },
        )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
    )
