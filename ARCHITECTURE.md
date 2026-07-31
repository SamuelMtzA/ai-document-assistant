# AI Document Assistant - Project Architecture

## Context

**Purpose:** A RAG (Retrieval-Augmented Generation) application for SDET technical interview preparation using Amazon Bedrock as the primary focus.

**Learning Objectives:**
- Understand AI/ML engineering fundamentals
- Implement production patterns for LLM-powered applications
- Build provider-agnostic architecture (Azure AI Foundry → Amazon Bedrock)

**Tech Stack:**
- Backend: FastAPI, Python 3.9.6
- Frontend: React/TypeScript
- Vector DB: ChromaDB (local)
- PDF Processing: PyMuPDF
- AI Providers: Azure AI Foundry (current), Amazon Bedrock (target)
- Testing: Pytest, Playwright

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           RAG PIPELINE                                       │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  INGESTION (PDF → Vector Store):                                           │
│  ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌──────────┐    ┌─────────┐ │
│  │   PDF   │───▶│ Extract │───▶│  Chunk  │───▶│ Embedding│───▶│ ChromaDB│ │
│  │  File   │    │  Text   │    │  500ch  │    │  Vector  │    │ Store   │ │
│  └─────────┘    └─────────┘    └─────────┘    └──────────┘    └─────────┘ │
│                                                                             │
│  QUERY (Question → Answer):                                                 │
│  ┌──────────┐    ┌─────────┐    ┌──────────┐    ┌─────────┐    ┌─────────┐ │
│  │ Question │───▶│ Embed   │───▶│ Vector   │───▶│  Build  │───▶│   LLM   │ │
│  │          │    │  Query  │    │  Search  │    │ Prompt  │    │ Generate│ │
│  └──────────┘    └─────────┘    └──────────┘    └─────────┘    └─────────┘ │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Directory Structure

```
ai-document-assistant/
├── backend/
│   ├── app/
│   │   ├── api/                    # API route handlers
│   │   │   └── __init__.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   └── schemas.py          # Pydantic models (DTOs)
│   │   ├── services/               # Core business logic
│   │   │   ├── __init__.py
│   │   │   ├── llm_service.py      # LLM generation (AZURE/BEDROCK)
│   │   │   ├── embedding_service.py # Text → Vector (AZURE/BEDROCK)
│   │   │   ├── vector_store.py     # ChromaDB operations
│   │   │   ├── pdf_service.py      # PDF extraction/chunking
│   │   │   ├── retriever.py        # Retrieval orchestration
│   │   │   └── prompt_builder.py   # Prompt templating
│   │   ├── config.py               # Configuration management
│   │   └── main.py                 # FastAPI application entry
│   ├── tests/
│   │   ├── unit/
│   │   │   ├── test_pdf_service.py
│   │   │   └── test_prompt_builder.py
│   │   ├── integration/
│   │   │   └── test_api.py
│   │   └── fixtures/
│   │       └── sample.pdf
│   ├── venv/                       # Python virtual environment
│   ├── .env                        # Environment variables (API keys)
│   └── requirements.txt
├── frontend/                       # React/TypeScript app (TODO)
├── data/
│   ├── uploads/                    # Uploaded PDFs
│   └── chromadb/                   # ChromaDB persistence
├── docs/                           # Documentation
└── ARCHITECTURE.md                 # This file
```

---

## Service Layer Architecture

### 1. PDF Service (`pdf_service.py`)
**Responsibility:** Extract text from PDFs and split into chunks

```
PDF File → PyMuPDF → Page Text → Character-based Split → Chunks
```

**Key Classes:**
- `PDFService` - Main service class
- `PDFProcessingError` - Custom exception

**Configuration:**
- `CHUNK_SIZE: 500` - Characters per chunk
- `CHUNK_OVERLAP: 50` - Overlap between chunks

**Key Methods:**
| Method | Input | Output | Purpose |
|--------|-------|--------|---------|
| `extract_text()` | File-like object | `List[PageContent]` | PDF → text per page |
| `create_chunks()` | `List[PageContent]` | `List[ChunkInfo]` | Text → overlapping chunks |

---

### 2. Embedding Service (`embedding_service.py`)
**Responsibility:** Convert text to numerical vectors

**Key Concept: Embeddings**
- Text → `[0.82, 0.35, -0.08, ...]` (512-dim vector)
- Similar text → Similar vectors
- Enables semantic search (not just keyword)

**Configuration:**
- `EMBEDDING_DIMENSIONS: 512` - Vector size (truncated from 1536)
- Deployment: `text-embedding-3-small`

**Key Methods:**
| Method | Input | Output | Purpose |
|--------|-------|--------|---------|
| `embed_text()` | `"Who founded Amazon?"` | `[0.82, ...]` | Single text → vector |
| `embed_batch()` | `["chunk1", "chunk2"]` | `[[0.82,...], [0.79,...]]` | Batch text → vectors |

**Provider Abstraction:**
```python
# Current: Azure OpenAI
self.client = AzureOpenAI(...)

# Future: Amazon Bedrock (only change this file)
# self.client = boto3.client('bedrock-runtime')
```

---

### 3. Vector Store (`vector_store.py`)
**Responsibility:** Store and search embedding vectors

**Key Concept: Vector Database**
- Traditional DB: Exact keyword match (`WHERE text LIKE '%Jeff%'`)
- Vector DB: Semantic similarity (`Find nearest to [0.82, ...]`)

**Storage Format:**
```
┌────────────────────────────────────────────────────────────────┐
│  chunk_id  │  embedding [512 dims]    │  text                 │
├────────────────────────────────────────────────────────────────┤
│  chunk_abc │  [0.12, -0.45, 0.78...] │  "Amazon was..."     │
│  chunk_def │  [0.85, 0.12, -0.33...] │  "by Jeff Bezos"      │
└────────────────────────────────────────────────────────────────┘
```

**Key Methods:**
| Method | Input | Output | Purpose |
|--------|-------|--------|---------|
| `add_document()` | `List[ChunkInfo]` | `document_id` | Store chunks with embeddings |
| `similarity_search()` | query text | `List[RetrievedChunk]` | Find similar chunks |

**Algorithm:** HNSW (Hierarchical Navigable Small World)
- Graph-based index for fast approximate nearest neighbor search
- O(log n) vs O(n) for brute force

---

### 4. Retriever (`retriever.py`)
**Responsibility:** Orchestrate retrieval pipeline

**RAG Pipeline:**
```
1. RETRIEVAL: Query → Embedding → Vector Search → Top-k chunks
2. AUGMENTATION: System Prompt + Chunks + Question = Full Prompt
3. GENERATION: LLM(Full Prompt) → Answer with Citations
```

**Key Methods:**
| Method | Input | Output | Purpose |
|--------|-------|--------|---------|
| `retrieve()` | question, top_k | `List[RetrievedChunk]` | Find relevant chunks |
| `retrieve_with_reranking()` | question, top_k | `List[RetrievedChunk]` | Retrieval + simple rerank |

---

### 5. Prompt Builder (`prompt_builder.py`)
**Responsibility:** Construct LLM prompts with context

**Prompt Structure:**
```
┌─────────────────────────────────────────────────────────────┐
│ SYSTEM: You are a helpful AI that answers ONLY from       │
│ provided context. Cite sources as [Page X].               │
├─────────────────────────────────────────────────────────────┤
│ CONTEXT:                                                  │
│ [Page 1] Amazon was founded in 1994 by Jeff Bezos...      │
│ [Page 1] AWS launched in 2002...                          │
├─────────────────────────────────────────────────────────────┤
│ Question: Who founded Amazon?                               │
├─────────────────────────────────────────────────────────────┤
│ Answer: Amazon was founded by Jeff Bezos [Page 1].         │
└─────────────────────────────────────────────────────────────┘
```

**Key Methods:**
| Method | Input | Output | Purpose |
|--------|-------|--------|---------|
| `build()` | question, chunks | prompt string | Create full prompt |
| `format_citations()` | chunks | `List[Citation]` | Format source references |

---

### 6. LLM Service (`llm_service.py`)
**Responsibility:** Generate responses using LLM

**Key Concept: LLM (Large Language Model)**
- Input: Text tokens → `[15496, 1917]`
- Transformer: Learns patterns from training data
- Output: Probability distribution over next token

**Configuration:**
- Deployment: `gpt-5-mini`
- Temperature: Not configurable (use default 1)

**Key Methods:**
| Method | Input | Output | Purpose |
|--------|-------|--------|---------|
| `generate()` | prompt | answer text | Generate LLM response |
| `health_check()` | - | `bool` | Verify service availability |

**Provider Abstraction:**
```python
# Current: Azure OpenAI Chat Completions
response = self.client.chat.completions.create(
    model=self.chat_deployment,
    messages=[{"role": "user", "content": prompt}]
)

# Future: Amazon Bedrock (only change this file)
# response = bedrock.invoke_model(...)
```

---

## API Endpoints

### Health Check
```
GET /health
Response: {"status": "healthy", "service": "ai-document-assistant"}
```

### Document Operations

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/documents/upload` | POST | Upload and index PDF |
| `/api/documents/query` | POST | Query indexed documents |
| `/api/documents/{document_id}/status` | GET | Check indexing status |
| `/api/documents/{document_id}` | DELETE | Remove from index |

### Request/Response Examples

**Upload:**
```bash
curl -X POST http://localhost:8000/api/documents/upload \
  -F "file=@document.pdf"
```
```json
{
  "document_id": "80dffce8-51b6-4ea3-88f4-dac38397c6c5",
  "filename": "document.pdf",
  "page_count": 5,
  "chunk_count": 23,
  "status": "indexed"
}
```

**Query:**
```bash
curl -X POST http://localhost:8000/api/documents/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What is Amazon?"}'
```
```json
{
  "answer": "Amazon was founded by Jeff Bezos in 1994 [Page 1]...",
  "citations": [{"chunk_id": "...", "page_number": 1, "text_preview": "..."}],
  "sources": [{"chunk_id": "...", "text": "...", "similarity_score": 0.85}]
}
```

---

## Configuration

### Environment Variables (`.env`)

```bash
# Azure AI Foundry
AZURE_OPENAI_API_KEY=<your-api-key>
AZURE_OPENAI_ENDPOINT=https://<resource>.services.ai.azure.com
AZURE_OPENAI_API_VERSION=2024-02-01

# Deployments (independent for provider-agnostic architecture)
AZURE_OPENAI_CHAT_DEPLOYMENT=gpt-5-mini       # For LLM responses
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-3-small  # For vectors
```

### Application Settings (`config.py`)

| Setting | Value | Purpose |
|---------|-------|---------|
| `CHUNK_SIZE` | 500 | Characters per text chunk |
| `CHUNK_OVERLAP` | 50 | Overlap to preserve context |
| `EMBEDDING_DIMENSIONS` | 512 | Vector size (truncated) |
| `TOP_K_RESULTS` | 5 | Chunks retrieved per query |
| `MAX_FILE_SIZE_MB` | 10 | PDF upload limit |

---

## Key AI Concepts

### 1. Embeddings
Text → numerical vectors where similar texts have similar vectors.

```
"Jeff Bezos company" → [0.82, 0.35, -0.08, ...]
"Amazon founder"     → [0.79, 0.38, -0.05, ...]  ← Similar!
"Pasta recipe"        → [-0.21, 0.45, 0.67, ...]  ← Different!
```

### 2. Chunking
Splitting documents into smaller pieces because:
- LLM context windows are limited
- Smaller chunks = more precise retrieval
- Enables accurate citations

### 3. Vector Similarity
Finding text by meaning, not keywords:
- Cosine similarity: Angle between vectors (0-1, higher = more similar)
- HNSW: Fast graph-based index for approximate nearest neighbor

### 4. RAG (Retrieval-Augmented Generation)
1. **Retrieve**: Find relevant document chunks
2. **Augment**: Add context to prompt
3. **Generate**: LLM produces grounded answer with citations

---

## Provider Abstraction Strategy

**Goal:** Swap Azure → Amazon Bedrock without changing business logic.

**Pattern:** Abstract API calls in service layer

```
┌─────────────────────────────────────────┐
│         Business Logic (Retriever)      │
│         doesn't know/care which         │
│         LLM provider is used            │
└─────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────┐
│     LLM Service (llm_service.py)       │
│  ┌─────────────┐  ┌─────────────────┐  │
│  │   Azure     │  │    Bedrock      │  │
│  │  OpenAI     │  │    (future)     │  │
│  └─────────────┘  └─────────────────┘  │
└─────────────────────────────────────────┘
```

**Files to change for Bedrock:**
1. `llm_service.py` - Replace AzureOpenAI client with boto3
2. `embedding_service.py` - Replace with Bedrock embeddings
3. `.env` - Update endpoint and credentials

---

## Testing

### Unit Tests (19 tests passing)
```bash
cd backend
source venv/bin/activate
pytest tests/unit/ -v
```

**Coverage:**
- `test_pdf_service.py` - PDF extraction and chunking
- `test_prompt_builder.py` - Prompt construction and citations

### Integration Tests
```bash
pytest tests/integration/ -v
```

---

## Running the Application

### Start Backend
```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### API Documentation
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Test RAG Pipeline
```bash
# 1. Upload PDF
curl -X POST http://localhost:8000/api/documents/upload \
  -F "file=@tests/fixtures/sample.pdf"

# 2. Query
curl -X POST http://localhost:8000/api/documents/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What is Amazon?"}'
```

---

## Git Workflow

```
main        ← Production-ready code
  ↑
develop     ← Integration branch (default)
  ↑
feature/*  ← Feature branches
```

**Branches:**
- `main` - Stable, production-ready
- `develop` - All completed features merged here
- `feature/azure-integration` - Azure implementation
- `feature/bedrock-migration` - Bedrock adaptation (future)

---

## Next Steps

1. **Complete Frontend** - React/TypeScript UI
2. **Amazon Bedrock Migration** - Swap Azure → Bedrock
3. **Add Authentication** - User management
4. **Deploy** - Cloud hosting (Azure, AWS)
5. **Add More Tests** - Integration, E2E with Playwright
