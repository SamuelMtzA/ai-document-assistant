"""
ChromaDB Vector Store Service

This service stores and retrieves embedding vectors for semantic search.

IMPORTANT CONCEPT: WHAT IS A VECTOR DATABASE?
==============================================
A vector database is specialized for storing and searching VECTORS (embeddings).

Traditional Database (PostgreSQL/MySQL):
┌─────────────────────────────────────────────────────────┐
│  id  │  filename   │  page  │  text                     │
├─────────────────────────────────────────────────────────┤
│  1   │  doc.pdf    │   5    │  "Amazon was founded..." │
│  2   │  doc.pdf    │   5    │  "by Jeff Bezos in..."   │
│  3   │  doc.pdf    │   6    │  "The company started.." │
└─────────────────────────────────────────────────────────┘
Query: SELECT * WHERE text LIKE '%Bezos%'
Problem: Exact keyword match only, misses synonyms

Vector Database (ChromaDB):
┌──────────────────────────────────────────────────────────────────┐
│  id  │  embedding [512 dims]                │  text              │
├──────────────────────────────────────────────────────────────────┤
│  1   │  [0.12, -0.45, 0.78, ...512 dims]   │  "Amazon was..."  │
│  2   │  [0.85, 0.12, -0.33, ...512 dims]    │  "by Jeff Bezos"  │
│  3   │  [0.23, -0.11, 0.56, ...512 dims]    │  "The company.."  │
└──────────────────────────────────────────────────────────────────┘
Query: Find top 5 nearest to [0.82, 0.35, -0.08, ...]
Result: Returns chunks with highest similarity scores ✓

REAL-WORLD ANALOGIES FOR VECTOR DATABASES:

1. Library Catalog → Vector Search:
   - Old catalog: Find books by exact title/author match
   - Vector search: Find books by theme/mood/topic similarity

2. Music Recommendation:
   - Spotify: "Songs like this one" based on audio features
   - Vector DB: Find text similar in meaning, not just keywords

3. Facial Recognition:
   - Store face embeddings (128-512 dimensional)
   - Find similar faces by comparing embeddings
   - Very fast with specialized indexes

WHY NOT USE POSTGRESQL FOR VECTORS?
===================================
PostgreSQL with pgvector extension CAN store vectors.
But specialized vector databases have advantages:

| Feature        | ChromaDB / Pinecone | PostgreSQL + pgvector |
|----------------|---------------------|-----------------------|
| Vector indexing| HNSW, ANNOY optimized| Basic HNSW            |
| Scale          | Millions of vectors | Thousands-1M vectors|
| Cloud-native   | Yes (managed)       | Requires setup        |
| Simplicity     | Simple API          | SQL + extension       |
| Filtering      | Metadata filtering  | SQL WHERE clauses     |

For our learning project: ChromaDB is perfect (simple, local, free)

HOW DOES SIMILARITY SEARCH WORK?
================================

Step 1: User asks "Who founded Amazon?"
Step 2: Question → Embedding → [0.82, 0.35, -0.08, ...]
Step 3: ChromaDB searches for nearest vectors

HNSW Algorithm (Hierarchical Navigable Small World):
Think of it like a map with different zoom levels:

                    [Query]
                       │
                   ┌───┴───┐
                   ▼       ▼
                 [A]     [B]     ← Zoom level 1 (fewer, important roads)
                / │ \     │ \
              ┌───┐┌───┐┌───┐
             [C][D][E][F][G][H]   ← Zoom level 2 (more, detailed roads)

HNSW works by:
1. Starting at top level, find nearest neighbor
2. Moving to next level, search near that neighbor
3. Gradually refining the search
4. Much faster than checking all vectors (O(log n) vs O(n))
"""

import logging
import uuid
from typing import List, Dict, Optional, Any
import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings
from app.models.schemas import ChunkInfo, RetrievedChunk, DocumentStatus

logger = logging.getLogger(__name__)


class VectorStore:
    """
    ChromaDB wrapper for storing and retrieving document embeddings.

    Key responsibilities:
    1. Store document chunks with their embeddings
    2. Perform similarity search for queries
    3. Manage document metadata

    Design decisions:
    - ChromaDB collection per "namespace" for isolation
    - Cosine similarity (most common for text embeddings)
    - Local persistence for learning (production would use cloud)
    """

    def __init__(self, embedding_service):
        """
        Initialize ChromaDB client and collection.

        ChromaDB concepts:
        - Client: Connection to the database
        - Collection: Like a table in SQL, groups related documents
        - Each collection has its own embeddings space
        """
        self.embedding_service = embedding_service

        # Initialize ChromaDB client with local persistence
        # In production: chromadb.Client() connects to cloud
        self.client = chromadb.PersistentClient(
            path=str(settings.CHROMADB_DIR),
            settings=ChromaSettings(
                anonymized_telemetry=False,  # Disable telemetry for privacy
                allow_reset=True,  # Allow resetting the database
            )
        )

        # Get or create our documents collection
        # The 'hnsw:space' parameter specifies the distance metric:
        # - "cosine": Cosine similarity (most common for text)
        # - "l2": Euclidean distance
        # - "ip": Inner product (dot product)
        self.collection = self.client.get_or_create_collection(
            name="documents",
            metadata={"hnsw:space": "cosine"},
        )

        # Track document metadata
        self.document_metadata: Dict[str, Dict[str, Any]] = {}

        logger.info(f"Initialized ChromaDB at {settings.CHROMADB_DIR}")
        logger.info(f"Collection '{self.collection.name}' has {self.collection.count()} items")

    async def add_document(
        self,
        chunks: List[ChunkInfo],
        filename: str,
    ) -> str:
        """
        Add a document's chunks to the vector store.

        IMPORTANT CONCEPT: INGESTION PIPELINE
        ======================================
        When a PDF is uploaded, this is what happens:

        1. PDF → Text extraction (PyMuPDF)
           "Amazon was founded by Jeff Bezos..." (full page text)

        2. Text → Chunks (PDFService)
           "Amazon was founded in 1994" (chunk 1)
           "by Jeff Bezos, who later..." (chunk 2)

        3. Chunks → Embeddings (EmbeddingService)
           [0.12, -0.45, ...] (vector 1)
           [0.85, 0.12, ...] (vector 2)

        4. Embeddings → ChromaDB (this method)
           Store vectors + original text + metadata

        5. Now ready for similarity search!

        Args:
            chunks: List of text chunks from the document
            filename: Original filename for metadata

        Returns:
            document_id: Unique identifier for this document

        For SDETs - What could go wrong:
        - Empty chunks list → nothing to store
        - Very large document → many API calls for embeddings
        - Duplicate document_id → ChromaDB handles gracefully (upsert)
        """
        document_id = str(uuid.uuid4())

        logger.info(f"Adding document {document_id} ({filename}) with {len(chunks)} chunks")

        # Generate embeddings for all chunks
        chunk_texts = [chunk.text for chunk in chunks]
        embeddings = self.embedding_service.embed_batch(chunk_texts)

        # Prepare data for ChromaDB
        # ChromaDB expects:
        # - ids: Unique identifiers for each embedding
        # - embeddings: The vector data
        # - documents: The original text (for retrieval)
        # - metadatas: Additional info (page number, etc.)

        ids = [chunk.chunk_id for chunk in chunks]
        documents = [chunk.text for chunk in chunks]
        metadatas = [
            {
                "document_id": document_id,
                "filename": filename,
                "page_number": chunk.page_number,
                "chunk_index": chunk.chunk_index,
            }
            for chunk in chunks
        ]

        # Add to collection
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

        # Track document metadata
        self.document_metadata[document_id] = {
            "filename": filename,
            "chunk_count": len(chunks),
            "status": "indexed",
        }

        logger.info(
            f"Document {document_id} indexed successfully. "
            f"Collection now has {self.collection.count()} total chunks"
        )

        return document_id

    def similarity_search(
        self,
        query: str,
        top_k: int = 5,
        document_id: Optional[str] = None,
    ) -> List[RetrievedChunk]:
        """
        Find chunks most similar to the query using vector similarity.

        IMPORTANT CONCEPT: SEMANTIC SEARCH vs KEYWORD SEARCH
        =====================================================

        Keyword Search (Traditional):
        ┌─────────────────────────────────────────────────────┐
        │ User: "Jeff Bezos company"                         │
        │ SQL: WHERE text LIKE '%Jeff%' AND text LIKE '%Bezos%' │
        │ Problem: Misses "Amazon's founder"                 │
        │ Problem: Returns "Jeff's Bezoss Cafe" (wrong!)     │
        └─────────────────────────────────────────────────────┘

        Semantic Search (Vector Search):
        ┌─────────────────────────────────────────────────────┐
        │ User: "Jeff Bezos company"                         │
        │ Query embedding: [0.82, 0.35, -0.08, ...]          │
        │ Find: Nearest vectors to query                     │
        │ Result: "Amazon was founded by Jeff Bezos" ✓       │
        │ Result: "Jeff's Bezoss Cafe" ✗ (different topic)  │
        └─────────────────────────────────────────────────────┘

        How similarity search works:

        1. Embed the query
           "Who founded Amazon?" → [0.82, 0.35, -0.08, ...]

        2. ChromaDB uses HNSW index to find nearest neighbors
           - Starts at random entry point
           - Navigates graph to find closest vectors
           - Much faster than comparing to all vectors

        3. Return top-k results with similarity scores
           - Score 0.94: "Amazon was founded by Jeff Bezos"
           - Score 0.87: "Jeff Bezos is Amazon's founder"
           - Score 0.65: "The company was incorporated..."

        Args:
            query: User's question (will be embedded)
            top_k: Number of results to return
            document_id: Optional filter to search within specific document

        Returns:
            List of RetrievedChunk objects with similarity scores

        For SDETs - What could go wrong:
        - Empty query → API error
        - No results → returns empty list (not an error!)
        - Very common words → low similarity to everything
        - Query in different language → poor results
        """
        logger.info(f"Performing similarity search for: '{query[:50]}...'")

        # Embed the query
        query_embedding = self.embedding_service.embed_text(query)

        # Build where clause for filtering by document
        where_filter = None
        if document_id:
            where_filter = {"document_id": document_id}

        # Execute query
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        # Parse results
        retrieved_chunks = []
        if results['ids'] and results['ids'][0]:
            for i, (chunk_id, text, metadata, distance) in enumerate(zip(
                results['ids'][0],
                results['documents'][0],
                results['metadatas'][0],
                results['distances'][0],
            )):
                # Convert distance to similarity score
                # ChromaDB uses distance (lower = more similar)
                # We display as similarity (higher = more similar)
                similarity_score = 1 - distance

                retrieved_chunks.append(RetrievedChunk(
                    chunk_id=chunk_id,
                    text=text,
                    page_number=metadata.get("page_number", 0),
                    similarity_score=similarity_score,
                ))

        logger.info(
            f"Found {len(retrieved_chunks)} relevant chunks "
            f"(top score: {retrieved_chunks[0].similarity_score if retrieved_chunks else 'N/A'})"
        )

        return retrieved_chunks

    def get_document_status(self, document_id: str) -> Optional[DocumentStatus]:
        """
        Get the indexing status of a document.

        For SDETs: Use this to verify document was indexed after upload.
        """
        if document_id not in self.document_metadata:
            return None

        metadata = self.document_metadata[document_id]

        return DocumentStatus(
            document_id=document_id,
            filename=metadata["filename"],
            status=metadata["status"],
            chunk_count=metadata["chunk_count"],
        )

    def delete_document(self, document_id: str) -> bool:
        """
        Delete a document from the vector store.

        ChromaDB doesn't support deleting by metadata directly,
        so we need to find the chunk IDs and delete them.

        For SDETs - What could go wrong:
        - Document not found → returns False
        - Delete fails → raises exception
        """
        if document_id not in self.document_metadata:
            return False

        # Find chunks belonging to this document
        # Note: This is a limitation of ChromaDB for learning
        # Production systems have better delete APIs
        results = self.collection.get(
            where={"document_id": document_id},
            include=["ids"],
        )

        if results['ids']:
            self.collection.delete(ids=results['ids'])

        # Remove from metadata tracking
        del self.document_metadata[document_id]

        logger.info(f"Deleted document {document_id}")
        return True
