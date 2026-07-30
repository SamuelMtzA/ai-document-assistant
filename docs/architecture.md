# AI Document Assistant - Architecture

## Overview

AI Document Assistant is a minimal RAG (Retrieval-Augmented Generation) application designed for learning AI engineering concepts. It demonstrates the complete RAG pipeline from document ingestion to question answering with citations.

## Architecture Layers

```
┌─────────────────────────────────────────────────────────────┐
│                    USER QUESTION                             │
│              "What is the main topic?"                      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                  EMBEDDING LAYER                             │
│         Converts question → vector [512 dims]                │
│         Same model used for documents                       │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                SIMILARITY SEARCH LAYER                       │
│         ChromaDB: Find top-k similar chunks                  │
│         HNSW algorithm for fast approximate nearest neighbor  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                 RETRIEVAL LAYER                              │
│         Fetches original text chunks + metadata               │
│         Returns: chunk_id, text, page_number, score          │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│               PROMPT BUILDER LAYER                           │
│         Combines: system_prompt + context + question         │
│         Formats citations for transparency                   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   LLM LAYER                                 │
│         Azure AI Foundry: GPT-4o-mini                        │
│         Returns: answer + citations                          │
└─────────────────────────────────────────────────────────────┘
```

## Component Architecture

```
ai-document-assistant/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point
│   │   ├── config.py           # Settings/configuration
│   │   ├── models/
│   │   │   └── schemas.py      # Pydantic models
│   │   ├── services/
│   │   │   ├── pdf_service.py       # PDF parsing
│   │   │   ├── embedding_service.py  # Text → vectors
│   │   │   ├── vector_store.py      # ChromaDB
│   │   │   ├── retriever.py         # Similarity search
│   │   │   ├── prompt_builder.py    # RAG prompts
│   │   │   └── llm_service.py       # Azure OpenAI
│   │   └── api/
│   │       └── routes.py        # API endpoints
│   ├── tests/
│   │   ├── unit/
│   │   └── integration/
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── components/
│   │   └── services/
│   ├── tests/
│   └── Dockerfile
├── docs/
│   ├── architecture.md
│   ├── aws-bedrock-mapping.md
│   ├── testing-strategy.md
│   ├── interview-notes.md
│   ├── sequence-diagrams.md
│   └── api-spec.md
└── docker-compose.yml
```

## Data Flow

### Phase 1: Document Ingestion

```
PDF Upload → PDF Service → Extracted Text → Chunking → Embedding → ChromaDB
     │                            │              │           │           │
     ▼                            ▼              ▼           ▼           ▼
  Validate                  PageContent      ChunkInfo   Vectors    Indexed
  Save file                (text per page)  (chunks)   (512-dim)  (ready)
```

### Phase 2: Query & Answer

```
User Question → Embed → Search → Retrieve → Build Prompt → LLM → Response
     │           │        │        │          │            │         │
     ▼           ▼        ▼        ▼          ▼            ▼         ▼
   Input    Query vec   Top-k   Relevant    Full prompt  GPT-4o   Answer
             (512-dim)  chunks  chunks     with rules   response + citations
```

## Technology Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| Frontend | React + TypeScript | User interface |
| Backend | FastAPI + Python | API server |
| LLM | Azure AI Foundry (GPT-4o-mini) | Answer generation |
| Embeddings | Azure OpenAI Embeddings | Text vectorization |
| Vector DB | ChromaDB | Similarity search |
| PDF Parsing | PyMuPDF | Text extraction |
| Testing | Pytest + Playwright | Quality assurance |
| Container | Docker | Deployment |

## Key Design Decisions

### 1. Separation of Concerns

Each service has a single responsibility:
- `pdf_service`: Only handles PDF text extraction
- `embedding_service`: Only converts text to vectors
- `vector_store`: Only stores and searches vectors
- `retriever`: Only retrieves relevant chunks
- `prompt_builder`: Only builds LLM prompts
- `llm_service`: Only communicates with LLM

### 2. Dependency Injection

Services are injected into FastAPI routes, making testing easier:

```python
@app.post("/api/documents/query")
async def query_document(
    request: QueryRequest,
    retriever: Retriever = Depends(lambda: app.state.retriever),
    prompt_builder: PromptBuilder = Depends(lambda: app.state.prompt_builder),
    llm_service: LLMService = Depends(lambda: app.state.llm_service),
):
    # Use services
```

### 3. Pydantic for Validation

All API inputs/outputs are validated using Pydantic models, ensuring type safety and automatic OpenAPI documentation.

### 4. ChromaDB for Vector Storage

ChromaDB is chosen for:
- Easy local development (no cloud setup)
- HNSW index for fast similarity search
- Simple API for embeddings
- Good educational tool

## Environment Variables

```bash
# Azure OpenAI
AZURE_OPENAI_API_KEY=your-key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com
AZURE_OPENAI_DEPLOYMENT=gpt-4o-mini
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-3-small
```

## Future Enhancements

- [ ] Add authentication/authorization
- [ ] Support multiple document uploads
- [ ] Add document deletion
- [ ] Implement hybrid search (keyword + semantic)
- [ ] Add re-ranking for better retrieval
- [ ] Support for Word/Docs documents
- [ ] Add conversation history
