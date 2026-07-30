# API Specification

## Overview

Base URL: `http://localhost:8000/api`

The API follows REST conventions with JSON request/response bodies.

---

## Endpoints

### 1. Health Check

**Endpoint:** `GET /health`

Check if the API is running.

**Response 200:**
```json
{
  "status": "healthy",
  "service": "ai-document-assistant"
}
```

---

### 2. Upload Document

**Endpoint:** `POST /api/documents/upload`

Upload and index a PDF document.

**Request:**
- Content-Type: `multipart/form-data`
- Body:
  - `file` (required): PDF file

**Response 200:**
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "amazon-10k.pdf",
  "page_count": 120,
  "chunk_count": 45,
  "status": "indexed"
}
```

**Response 400 (Invalid File Type):**
```json
{
  "error": "invalid_file_type",
  "message": "File must be a PDF. Received: text/plain"
}
```

**Response 413 (File Too Large):**
```json
{
  "error": "file_too_large",
  "message": "File exceeds 10MB limit"
}
```

**Response 500 (Processing Error):**
```json
{
  "error": "processing_error",
  "message": "Failed to process document: Invalid PDF structure"
}
```

---

### 3. Query Document

**Endpoint:** `POST /api/documents/query`

Ask a question about the indexed document.

**Request:**
```json
{
  "question": "Who founded Amazon and when?",
  "top_k": 5
}
```

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `question` | string | Yes | - | The question to answer |
| `top_k` | integer | No | 5 | Number of chunks to retrieve (1-20) |

**Response 200:**
```json
{
  "answer": "According to the document, Amazon was founded in 1994 by Jeff Bezos [Page 3]. The company started as an online bookstore before expanding into other areas [Page 5].",
  "citations": [
    {
      "chunk_id": "chunk_001",
      "page_number": 3,
      "text_preview": "Amazon was founded in 1994 by Jeff Bezos, who later expanded..."
    },
    {
      "chunk_id": "chunk_015",
      "page_number": 5,
      "text_preview": "The company started as an online bookstore and subsequently..."
    }
  ],
  "sources": [
    {
      "chunk_id": "chunk_001",
      "text": "Amazon was founded in 1994 by Jeff Bezos...",
      "page_number": 3,
      "similarity_score": 0.94
    },
    {
      "chunk_id": "chunk_015",
      "text": "The company started as an online bookstore...",
      "page_number": 5,
      "similarity_score": 0.87
    }
  ]
}
```

**Response 404 (No Document):**
```json
{
  "error": "document_not_found",
  "message": "No document has been indexed yet"
}
```

**Response 422 (Validation Error):**
```json
{
  "error": "validation_error",
  "message": "Question must be between 1 and 1000 characters"
}
```

---

### 4. Get Document Status

**Endpoint:** `GET /api/documents/{document_id}/status`

Get the indexing status of a document.

**Response 200:**
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "amazon-10k.pdf",
  "status": "indexed",
  "page_count": 120,
  "chunk_count": 45
}
```

**Response 404 (Not Found):**
```json
{
  "error": "document_not_found",
  "message": "Document 550e8400-e29b-41d4-a716-446655440000 not found"
}
```

---

### 5. Delete Document

**Endpoint:** `DELETE /api/documents/{document_id}`

Delete a document from the index.

**Response 200:**
```json
{
  "message": "Document 550e8400-e29b-41d4-a716-446655440000 deleted successfully"
}
```

**Response 404 (Not Found):**
```json
{
  "error": "document_not_found",
  "message": "Document 550e8400-e29b-41d4-a716-446655440000 not found"
}
```

---

## Data Models

### DocumentUploadResponse

| Field | Type | Description |
|-------|------|-------------|
| `document_id` | string (UUID) | Unique identifier for the uploaded document |
| `filename` | string | Original filename |
| `page_count` | integer | Number of pages in PDF |
| `chunk_count` | integer | Number of text chunks created |
| `status` | string | "indexed" or "processing" |

### QueryRequest

| Field | Type | Description |
|-------|------|-------------|
| `question` | string | User's question (1-1000 chars) |
| `top_k` | integer | Chunks to retrieve (1-20, default 5) |

### AnswerResponse

| Field | Type | Description |
|-------|------|-------------|
| `answer` | string | LLM's answer grounded in context |
| `citations` | Citation[] | References to source chunks |
| `sources` | RetrievedChunk[] | Full retrieved chunks with scores |

### RetrievedChunk

| Field | Type | Description |
|-------|------|-------------|
| `chunk_id` | string | Unique chunk identifier |
| `text` | string | Full text content |
| `page_number` | integer | Source page number |
| `similarity_score` | float | Relevance score (0-1) |

### Citation

| Field | Type | Description |
|-------|------|-------------|
| `chunk_id` | string | Reference to source chunk |
| `page_number` | integer | Page number in original document |
| `text_preview` | string | First 200 characters of cited text |

### ErrorResponse

| Field | Type | Description |
|-------|------|-------------|
| `error` | string | Error code |
| `message` | string | Human-readable error message |

---

## Example API Calls

### Upload Document (curl)

```bash
curl -X POST http://localhost:8000/api/documents/upload \
  -F "file=@document.pdf"
```

### Query Document (curl)

```bash
curl -X POST http://localhost:8000/api/documents/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is the main topic of this document?",
    "top_k": 5
  }'
```

### Get Status (curl)

```bash
curl http://localhost:8000/api/documents/550e8400-e29b-41d4-a716-446655440000/status
```

### Delete Document (curl)

```bash
curl -X DELETE http://localhost:8000/api/documents/550e8400-e29b-41d4-a716-446655440000
```

---

## OpenAPI / Swagger

The API automatically generates OpenAPI documentation at:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

---

## Rate Limits

Currently no rate limits enforced (development mode).

For production, implement:
- Rate limiting per IP
- Rate limiting per user (if auth added)
- Request size limits

---

## Error Codes

| HTTP Status | Error Code | Description |
|-------------|------------|-------------|
| 400 | `invalid_file_type` | File must be PDF |
| 400 | `invalid_request` | Malformed request |
| 404 | `document_not_found` | Document ID not found |
| 413 | `file_too_large` | Exceeds 10MB limit |
| 422 | `validation_error` | Request validation failed |
| 429 | `rate_limited` | Too many requests |
| 500 | `processing_error` | PDF processing failed |
| 500 | `query_error` | Query processing failed |
| 500 | `service_unavailable` | External service error |

---

## Authentication

Currently none (development mode).

For production, consider:
- API key authentication
- JWT tokens
- OAuth 2.0
- AWS IAM (for Bedrock)

---

## Versioning

API versioning via URL path (`/api/v1/`).

Current version: v1 (implicit, no prefix)

Future: `/api/v2/...`

---

## Common Issues

### 1. Upload Fails

**Symptoms:** POST returns 500

**Possible causes:**
- Corrupted PDF
- Password-protected PDF
- Out of disk space
- ChromaDB write error

**Debugging:**
```bash
# Check logs
docker-compose logs backend | grep -i error

# Check disk space
df -h

# Test PDF locally
python -c "import fitz; doc = fitz.open('document.pdf')"
```

### 2. Query Returns No Results

**Symptoms:** Empty `sources` array

**Possible causes:**
- No document indexed
- Query too unrelated to document
- ChromaDB collection deleted

**Debugging:**
```bash
# Check if document exists
curl http://localhost:8000/api/documents/{id}/status

# Re-index document
curl -X POST http://localhost:8000/api/documents/upload -F "file=@doc.pdf"
```

### 3. LLM Timeout

**Symptoms:** Request hangs > 60s

**Possible causes:**
- Azure OpenAI slow to respond
- Network connectivity
- Model overloaded

**Debugging:**
```bash
# Check Azure OpenAI status
# https://status.azure.com/

# Test API key
curl https://your-resource.openai.azure.com/openai/deployments/gpt-4o-mini/chat/completions \
  -H "api-key: YOUR_KEY" \
  -d '{"messages":[{"role":"user","content":"Hi"}]}'
```

---

## Future API Additions

Potential endpoints for future versions:

- `GET /api/documents` - List all indexed documents
- `GET /api/documents/{id}/chunks` - Get all chunks for a document
- `POST /api/documents/batch` - Bulk upload multiple PDFs
- `GET /api/stats` - Usage statistics
- `POST /api/feedback` - Submit answer feedback
