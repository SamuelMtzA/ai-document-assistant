# Sequence Diagrams

This document contains ASCII sequence diagrams illustrating the data flow through the AI Document Assistant system.

---

## Document Upload Sequence

```
┌─────────┐     ┌─────────┐     ┌────────────┐     ┌─────────────┐     ┌───────────┐
│  User   │     │ Frontend │     │  FastAPI   │     │ PDF Service │     │  ChromaDB │
└────┬────┘     └────┬────┘     └──────┬─────┘     └──────┬──────┘     └─────┬─────┘
     │                │                 │                 │                 │
     │  1. Upload PDF │                 │                 │                 │
     │───────────────▶│                 │                 │                 │
     │                │                 │                 │                 │
     │  2. POST /upload│                │                 │                 │
     │────────────────│────────────────▶│                 │                 │
     │                │                 │                 │                 │
     │  3. Validate file│               │                 │                 │
     │                │                 │◀────────────────│                 │
     │                │                 │                 │                 │
     │  4. Extract text│                │                 │                 │
     │                │                 │────────────────▶│                 │
     │                │                 │                 │                 │
     │  5. Return pages│                │                 │                 │
     │                │                 │◀────────────────│                 │
     │                │                 │                 │                 │
     │  6. Create chunks│               │                 │                 │
     │                │                 │◀────────────────│                 │
     │                │                 │                 │                 │
     │  7. Generate embeddings│         │                 │                 │
     │                │                 │────────────────▶│                 │
     │                │                 │                 │                 │
     │                │                 │◀────────────────│                 │
     │                │                 │                 │                 │
     │  8. Store vectors│               │                 │                 │
     │                │                 │────────────────▶│                 │
     │                │                 │                 │                 │
     │  9. Return doc_id│               │                 │                 │
     │                │                 │◀────────────────│                 │
     │                │                 │                 │                 │
     │  10. Response │                 │                 │                 │
     │◀──────────────│─────────────────│                 │                 │
     │                │                 │                 │                 │
     │  Show indexed │                 │                 │                 │
     │◀──────────────│                 │                 │                 │
     │                │                 │                 │                 │
```

**Step-by-step:**
1. User selects PDF file in frontend
2. Frontend sends POST to `/api/documents/upload`
3. FastAPI validates file type (must be PDF)
4. PDF Service extracts text from each page
5. PDF Service returns list of PageContent objects
6. PDF Service splits text into chunks
7. Embedding Service converts chunks to vectors
8. Vector Store (ChromaDB) stores vectors with metadata
9. ChromaDB returns document_id
10. FastAPI returns success response to frontend

---

## Query Sequence (RAG Pipeline)

```
┌─────────┐     ┌─────────┐     ┌─────────┐     ┌──────────┐     ┌─────────────┐
│  User   │     │ Frontend │     │ FastAPI │     │ Embedding │     │  ChromaDB   │
└────┬────┘     └────┬────┘     └────┬────┘     └────┬─────┘     └──────┬──────┘
     │                │               │               │                   │
     │  1. Ask question│             │               │                   │
     │───────────────▶│               │               │                   │
     │                │               │               │                   │
     │  2. POST /query│              │               │                   │
     │────────────────│──────────────▶│               │                   │
     │                │               │               │                   │
     │  3. Generate query embedding│ │               │                   │
     │                │               │──────────────▶│                   │
     │                │               │               │                   │
     │  4. Return embedding│         │               │                   │
     │                │               │◀──────────────│                   │
     │                │               │               │                   │
     │  5. Search vectors│           │               │                   │
     │                │               │──────────────▶│                   │
     │                │               │               │                   │
     │  6. Return top-k chunks│       │               │                   │
     │                │               │◀──────────────│                   │
     │                │               │               │                   │
     │  7. Build prompt│              │               │                   │
     │                │               │◀──────────────│                   │
     │                │               │               │                   │
     │  8. Send to LLM│              │               │                   │
     │                │               │──────────────▶│                   │
     │                │               │               │    ┌───────────┐ │
     │                │               │               │───▶│ Azure AI  │ │
     │                │               │               │    │  Foundry  │ │
     │                │               │               │◀───│           │ │
     │                │               │               │    └───────────┘ │
     │  9. Return answer│            │               │                   │
     │                │               │◀──────────────│                   │
     │                │               │               │                   │
     │  10. Format citations│         │               │                   │
     │                │               │◀──────────────│                   │
     │                │               │               │                   │
     │  11. Response │               │               │                   │
     │◀──────────────│───────────────│               │                   │
     │                │               │               │                   │
     │  Show answer  │               │               │                   │
     │◀──────────────│               │               │                   │
     │                │               │               │                   │
```

**Step-by-step:**
1. User types question in frontend
2. Frontend sends POST to `/api/documents/query`
3. Embedding Service converts question to vector
4. ChromaDB finds top-k similar chunks using HNSW
5. Retrieved chunks are returned
6. Prompt Builder creates full prompt with system instructions + context
7. LLM Service sends prompt to Azure AI Foundry
8. GPT-4o-mini generates answer
9. Answer is returned to FastAPI
10. Citations are formatted from retrieved chunks
11. Response sent to frontend with answer + citations + sources

---

## Embedding Generation Flow

```
┌─────────────┐     ┌─────────────────┐     ┌──────────────────┐
│   Text      │     │ Embedding       │     │   Azure OpenAI   │
│   Input     │     │ Service         │     │   API            │
└──────┬──────┘     └────────┬────────┘     └────────┬─────────┘
       │                     │                        │
       │  "Who founded      │                        │
       │   Amazon?"         │                        │
       │───────────────────▶│                        │
       │                     │                        │
       │                     │  POST /embeddings     │
       │                     │─────────────────────▶│
       │                     │                        │
       │                     │  {                    │
       │                     │    "input": "Who...", │
       │                     │    "model": "text-...",│
       │                     │    "dimensions": 512   │
       │                     │  }                    │
       │                     │                        │
       │                     │  {                    │
       │                     │    "data": [{        │
       │                     │      "embedding":     │
       │                     │        [0.82, 0.35,  │
       │                     │         -0.08, ...]  │
       │                     │    }]                │
       │                     │  }                   │
       │                     │◀─────────────────────│
       │                     │                        │
       │  [0.82, 0.35, ...] │                        │
       │◀───────────────────│                        │
       │                     │                        │
```

---

## ChromaDB Similarity Search Flow

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Query     │     │   HNSW      │     │   ChromaDB  │     │   Vector    │
│   Vector    │     │   Index     │     │   Storage   │     │   Compare   │
└──────┬──────┘     └──────┬──────┘     └──────┬──────┘     └──────┬──────┘
       │                   │                   │                   │
       │ [0.82, 0.35,...] │                   │                   │
       │──────────────────▶│                   │                   │
       │                   │                   │                   │
       │  Start search    │                   │                   │
       │                   │                   │                   │
       │  Traverse graph  │                   │                   │
       │  (log n steps)   │                   │                   │
       │◀────────────────│                   │                   │
       │                   │                   │                   │
       │                   │  Get candidate IDs│                   │
       │                   │──────────────────▶│                   │
       │                   │                   │                   │
       │                   │  [id1, id2, ...] │                   │
       │                   │◀──────────────────│                   │
       │                   │                   │                   │
       │  Compare vectors │                   │                   │
       │                   │◀─────────────────────────────────────│
       │                   │                   │                   │
       │                   │  Return ranked   │                   │
       │  Top-k results   │  by similarity   │                   │
       │◀────────────────│                   │                   │
       │                   │                   │                   │
```

---

## Error Handling Flow

```
┌─────────┐     ┌─────────┐     ┌─────────────────┐     ┌──────────────┐
│  User   │     │ Frontend │     │    FastAPI      │     │   Service    │
└────┬────┘     └────┬────┘     └────────┬────────┘     └──────┬───────┘
     │                │                  │                     │
     │  Upload PDF   │                  │                     │
     │──────────────▶│                  │                     │
     │                │                  │                     │
     │  POST /upload │                  │                     │
     │────────────────│────────────────▶│                     │
     │                │                  │                     │
     │                │   Validate      │                     │
     │                │   (not PDF)     │                     │
     │                │                  │                     │
     │                │   HTTP 400      │                     │
     │  Error:       │◀────────────────│                     │
     │  "Must be PDF"│                  │                     │
     │◀──────────────│                  │                     │
     │                │                  │                     │
     │  Show error   │                  │                     │
     │  in UI        │                  │                     │
     │◀──────────────│                  │                     │
     │                │                  │                     │
     │  Upload PDF   │                  │                     │
     │  (valid)      │                  │                     │
     │──────────────▶│                  │                     │
     │                │                  │                     │
     │  POST /upload │                  │                     │
     │────────────────│────────────────▶│                     │
     │                │                  │                     │
     │                │                  │  Extract text      │
     │                │                  │───────────────────▶│
     │                │                  │                     │
     │                │                  │  Error: Corrupt PDF│
     │                │                  │◀──────────────────│
     │                │                  │                     │
     │                │                  │  HTTP 500           │
     │  Error:       │◀────────────────│                     │
     │  "Processing  │                  │                     │
     │   failed"     │                  │                     │
     │◀──────────────│                  │                     │
     │                │                  │                     │
```

---

## Service Dependency Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                         FastAPI App                              │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │                    State Managers                           │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐    │  │
│  │  │ pdf_service │  │ vector_store│  │  llm_service    │    │  │
│  │  └──────┬──────┘  └──────┬──────┘  └────────┬────────┘    │  │
│  │         │                │                   │              │  │
│  │         │                │                   │              │  │
│  │         │         ┌──────┴──────┐          │              │  │
│  │         │         │  embedding_ │          │              │  │
│  │         │         │  service    │          │              │  │
│  │         │         └──────┬──────┘          │              │  │
│  │         │                │                   │              │  │
│  │         │                │                   │              │  │
│  │         ▼                ▼                   ▼              │  │
│  │  ┌─────────────────────────────────────────────────────┐   │  │
│  │  │                   ChromaDB                           │   │  │
│  │  │  ┌───────────┐  ┌───────────┐  ┌───────────┐      │   │  │
│  │  │  │ documents │  │   HNSW    │  │  Metadata │      │   │  │
│  │  │  │  Collection│  │   Index   │  │   Store   │      │   │  │
│  │  │  └───────────┘  └───────────┘  └───────────┘      │   │  │
│  │  └─────────────────────────────────────────────────────┘   │  │
│  └───────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  Azure OpenAI  │
                    │  (GPT-4o-mini) │
                    │  + Embeddings   │
                    └─────────────────┘
```

---

## Component Interaction Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                                  │
│                     (React + TypeScript)                               │
└─────────────────────────────────────────────────────────────────────────┘
                                │
                                │ HTTP/REST
                                ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                          FASTAPI BACKEND                                │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐        │
│  │  Upload │    │  Query   │    │  Status  │    │  Delete  │        │
│  │ Endpoint │    │ Endpoint │    │ Endpoint │    │ Endpoint │        │
│  └────┬─────┘    └────┬─────┘    └────┬─────┘    └────┬─────┘        │
│       │                │               │               │               │
│       └────────────────┴───────────────┴───────────────┘               │
│                               │                                         │
│                               ▼                                         │
│  ┌─────────────────────────────────────────────────────────────────┐  │
│  │                    SERVICE LAYER                                   │  │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌────────┐ │  │
│  │  │   PDF   │  │Embedding│  │ Vector  │  │  Retri- │  │ Prompt │ │  │
│  │  │ Service │  │ Service │  │  Store  │  │  ever   │  │Builder │ │  │
│  │  └────┬────┘  └────┬────┘  └────┬────┘  └────┬────┘  └────┬───┘ │  │
│  │       │             │            │             │            │      │  │
│  │       │             │            │             │            │      │  │
│  │       ▼             ▼            │             │            ▼      │  │
│  │  ┌─────────┐  ┌─────────┐        │             │      ┌─────────┐ │  │
│  │  │  PyMuPDF │  │  Azure  │      │             │      │  Azure  │ │  │
│  │  │         │  │ OpenAI  │      │             │      │ OpenAI  │ │  │
│  │  └─────────┘  └─────────┘      │             │      │ (GPT)   │ │  │
│  │                             │             │      └─────────┘ │  │
│  │                             ▼             │                 │  │
│  │                       ┌───────────┐        │                 │  │
│  │                       │ ChromaDB  │        │                 │  │
│  │                       │  (HNSW)   │◀────────┘                 │  │
│  │                       └───────────┘                            │  │
│  └─────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────┘
```
