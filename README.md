# AI Document Assistant

A minimal RAG (Retrieval-Augmented Generation) application for learning AI engineering concepts. This project demonstrates the complete RAG pipeline from document ingestion to question answering with citations.

## Overview

This application allows users to:
1. Upload a PDF document
2. Ask questions about the document's content
3. Receive answers grounded in the document with citations

## Architecture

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
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                SIMILARITY SEARCH LAYER                       │
│         ChromaDB: Find top-k similar chunks                  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                 RETRIEVAL LAYER                              │
│         Returns: chunk_id, text, page_number, score          │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│               PROMPT BUILDER LAYER                           │
│         Combines: system_prompt + context + question         │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   LLM LAYER                                  │
│         Azure AI Foundry: GPT-4o-mini                        │
└─────────────────────────────────────────────────────────────┘
```

## Tech Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Frontend** | React + TypeScript | User interface |
| **Backend** | FastAPI + Python | API server |
| **LLM** | Azure AI Foundry (GPT-4o-mini) | Answer generation |
| **Embeddings** | Azure OpenAI Embeddings | Text vectorization |
| **Vector DB** | ChromaDB | Similarity search |
| **PDF Parsing** | PyMuPDF | Text extraction |
| **Testing** | Pytest + Playwright | Quality assurance |
| **Container** | Docker | Deployment |

## Project Structure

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
│   │   │   ├── DocumentUploader.tsx
│   │   │   └── ChatInterface.tsx
│   │   ├── services/
│   │   │   └── api.ts
│   │   └── types/
│   │       └── index.ts
│   ├── tests/
│   │   └── app.spec.ts
│   └── Dockerfile
├── docs/
│   ├── architecture.md
│   ├── aws-bedrock-mapping.md
│   ├── testing-strategy.md
│   ├── interview-notes.md
│   ├── sequence-diagrams.md
│   └── api-spec.md
├── docker-compose.yml
└── README.md
```

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- Docker (optional)
- Azure OpenAI API access

### Backend Setup

```bash
cd backend
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Environment Variables

Create `backend/.env` from the example:

```bash
cp .env.example .env
```

Edit `.env` with your Azure OpenAI credentials:
```bash
AZURE_OPENAI_API_KEY=your-api-key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com
AZURE_OPENAI_DEPLOYMENT=gpt-4o-mini
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-3-small
```

### Run Backend

```bash
uvicorn app.main:app --reload --port 8000
```

API documentation available at: http://localhost:8000/docs

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Frontend available at: http://localhost:3000

### Docker (Recommended)

```bash
docker-compose up --build
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/api/documents/upload` | Upload PDF document |
| POST | `/api/documents/query` | Ask question about document |
| GET | `/api/documents/{id}/status` | Get document status |
| DELETE | `/api/documents/{id}` | Delete document |

## Documentation

See the `docs/` folder for detailed documentation:

- [Architecture](docs/architecture.md) - System design and components
- [AWS Bedrock Mapping](docs/aws-bedrock-mapping.md) - Azure to AWS comparison
- [Testing Strategy](docs/testing-strategy.md) - QA approach for AI applications
- [Interview Notes](docs/interview-notes.md) - RAG interview questions and answers
- [Sequence Diagrams](docs/sequence-diagrams.md) - Data flow diagrams
- [API Spec](docs/api-spec.md) - Complete API reference

## Roadmap

- [ ] Add authentication/authorization
- [ ] Support multiple document uploads
- [ ] Implement hybrid search (keyword + semantic)
- [ ] Add re-ranking for better retrieval
- [ ] Support Word/Docs documents
- [ ] Add conversation history
- [ ] Implement streaming responses

## License

MIT License - see [LICENSE](LICENSE) for details.

## Contributing

This is a learning project. Contributions for educational purposes are welcome.
