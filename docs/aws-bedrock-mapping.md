# AWS Bedrock Mapping

This document maps every Azure AI Foundry component to its Amazon Bedrock equivalent.

## Overview

Both Azure AI Foundry and Amazon Bedrock provide managed LLM services with:
- Multiple model options
- API access for inference
- Embedding generation
- Enterprise security features

However, their architectures, APIs, and ecosystem differ significantly.

## Component Mapping Table

| Component | Azure AI Foundry | Amazon Bedrock |
|-----------|-----------------|----------------|
| **LLM** | GPT-4o, GPT-4o-mini, GPT-4 Turbo | Claude 3.5 Sonnet, Claude 3 Haiku, Llama 3, Titan |
| **Embeddings** | text-embedding-3-small, ada-002 | Titan Embeddings, Cohere Embeddings |
| **Vector DB** | ChromaDB (local), AI Search | Aurora + pgvector, Vectorize |
| **API Framework** | FastAPI + Azure OpenAI SDK | FastAPI + boto3 / Bedrock SDK |
| **Authentication** | API Key | AWS IAM / SSO |
| **Deployment** | Azure Managed | AWS Managed |

## Detailed Mapping

### LLM Services

#### Azure: Azure AI Foundry (GPT-4o-mini)

```python
# Azure OpenAI SDK
from openai import AzureOpenAI

client = AzureOpenAI(
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    api_version="2024-02-01",
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT")
)

response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[
        {"role": "system", "content": "You are helpful."},
        {"role": "user", "content": "Who founded Amazon?"}
    ],
    temperature=0.0,
    max_tokens=1000
)
```

#### AWS: Amazon Bedrock (Claude 3.5 Sonnet)

```python
# AWS boto3 Bedrock Runtime
import boto3
import json

bedrock = boto3.client("bedrock-runtime", region_name="us-east-1")

response = bedrock.invoke_model(
    modelId="anthropic.claude-3-5-sonnet-20241022-2",
    contentType="application/json",
    accept="application/json",
    body=json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 1000,
        "temperature": 0.0,
        "messages": [
            {
                "role": "user",
                "content": "Who founded Amazon?"
            }
        ]
    })
)

result = json.loads(response["body"].read().decode())
```

### Embedding Services

#### Azure: Azure OpenAI Embeddings

```python
# Azure OpenAI SDK
response = client.embeddings.create(
    input="Your text here",
    model="text-embedding-3-small",
    dimensions=512
)

embedding = response.data[0].embedding
```

#### AWS: Amazon Titan Embeddings

```python
# AWS boto3 Bedrock
response = bedrock.invoke_model(
    modelId="amazon.titan-embed-text-v1",
    contentType="application/json",
    accept="application/json",
    body=json.dumps({
        "inputText": "Your text here"
    })
)

result = json.loads(response["body"].read().decode())
embedding = result["embedding"]
```

### Vector Databases

#### Azure: ChromaDB (Local Development)

```python
import chromadb

client = chromadb.PersistentClient(path="./data/chromadb")
collection = client.get_or_create_collection(
    name="documents",
    metadata={"hnsw:space": "cosine"}
)

# Add vectors
collection.add(
    ids=["chunk_1", "chunk_2"],
    embeddings=[[0.1, 0.2, ...], [0.3, 0.4, ...]],
    documents=["Text one", "Text two"],
    metadatas=[{"page": 1}, {"page": 2}]
)

# Search
results = collection.query(
    query_embeddings=[[0.1, 0.2, ...]],
    n_results=5
)
```

#### AWS: Amazon Aurora + pgvector

```sql
-- Create extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Create table with vector column
CREATE TABLE document_chunks (
    id SERIAL PRIMARY KEY,
    chunk_id VARCHAR(50) UNIQUE,
    text TEXT,
    embedding vector(1536),
    page_number INTEGER,
    metadata JSONB
);

-- Create HNSW index
CREATE INDEX ON document_chunks
USING hnsw (embedding vector_cosine_ops);

-- Insert
INSERT INTO document_chunks (chunk_id, text, embedding, page_number)
VALUES ('chunk_1', 'Text one', '[0.1, 0.2, ...]::vector', 1);

-- Search (similarity search)
SELECT chunk_id, text, 1 - (embedding <=> '[0.1, 0.2, ...]::vector') AS similarity
FROM document_chunks
ORDER BY embedding <=> '[0.1, 0.2, ...]::vector'
LIMIT 5;
```

### API Frameworks

#### Azure: FastAPI + Azure SDK

```python
from fastapi import FastAPI
from openai import AzureOpenAI

app = FastAPI()
client = AzureOpenAI(...)

@app.post("/api/chat")
async def chat(request: ChatRequest):
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=request.messages
    )
    return {"answer": response.choices[0].message.content}
```

#### AWS: FastAPI + boto3

```python
from fastapi import FastAPI
import boto3

app = FastAPI()
bedrock = boto3.client("bedrock-runtime", region_name="us-east-1")

@app.post("/api/chat")
async def chat(request: ChatRequest):
    response = bedrock.invoke_model(
        modelId="anthropic.claude-3-5-sonnet-20241022-2",
        body=json.dumps({
            "messages": request.messages,
            "max_tokens": 1000
        })
    )
    result = json.loads(response["body"].read().decode())
    return {"answer": result["content"][0]["text"]}
```

### Authentication

#### Azure: API Key

```bash
# Environment variable
AZURE_OPENAI_API_KEY=your-api-key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com
```

#### AWS: AWS IAM

```bash
# AWS credentials (from environment or ~/.aws/credentials)
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
AWS_REGION=us-east-1

# Or use AWS SSO
aws sso login --profile your-profile
```

## Key Differences

### 1. API Structure

| Aspect | Azure | AWS |
|--------|-------|-----|
| **Request Format** | OpenAI-compatible JSON | Custom JSON with `anthropic_version` |
| **Response Format** | Standard JSON | Nested JSON with `content` blocks |
| **Model ID** | Deployment name (e.g., "gpt-4o-mini") | Full model ID (e.g., "anthropic.claude-3-5-sonnet-20241022-2") |

### 2. Context Window

| Model | Context Window |
|-------|---------------|
| GPT-4o-mini | 128,000 tokens |
| Claude 3.5 Sonnet | 200,000 tokens |
| Llama 3 70B | 128,000 tokens |
| Titan Text G1 | 8,192 tokens |

### 3. Pricing Models

| Provider | Pricing |
|----------|---------|
| Azure OpenAI | Per token (input + output) |
| Amazon Bedrock | Per token (varies by model) |

### 4. Managed Services

| Azure | AWS Equivalent | Notes |
|-------|---------------|-------|
| Azure AI Search | Amazon Kendra | Enterprise search with built-in RAG |
| Azure OpenAI | Amazon Bedrock | LLM access |
| Azure Cosmos DB | Amazon DynamoDB | NoSQL with vector support |

## Migration Strategy

To migrate from Azure to AWS:

1. **Replace LLM Client**
   - Azure: `openai.AzureOpenAI`
   - AWS: `boto3.client("bedrock-runtime")`

2. **Update Embedding Calls**
   - Azure: `client.embeddings.create()`
   - AWS: `bedrock.invoke_model(modelId="amazon.titan-embed-text-v1")`

3. **Replace Vector Store** (if using cloud)
   - Azure: Azure AI Search
   - AWS: Aurora + pgvector or Vectorize

4. **Update Authentication**
   - Azure: API key in header
   - AWS: IAM credentials + signing

## Interview Questions

**Q: How does Amazon Bedrock differ from Azure AI Foundry?**
A: Both provide managed LLM access, but Bedrock uses AWS IAM for authentication and boto3 for API calls, while Azure uses API keys and OpenAI-compatible SDKs. Bedrock offers Claude models; Azure offers GPT models.

**Q: What is the advantage of Amazon Kendra over building RAG with ChromaDB?**
A: Amazon Kendra is a managed enterprise search service with built-in document connectors, OCR, and semantic search. Building with ChromaDB gives more control but requires managing infrastructure.

**Q: How would you migrate a RAG application from Azure to AWS?**
A: Replace the OpenAI SDK with boto3 Bedrock calls, swap Azure embeddings for Titan/Cohere, migrate ChromaDB to Aurora+pgvector, and update authentication from API keys to IAM roles.

## Resources

- [Amazon Bedrock Documentation](https://docs.aws.amazon.com/bedrock/)
- [AWS boto3 Bedrock Runtime](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-runtime.html)
- [Amazon Titan Embeddings](https://docs.aws.amazon.com/bedrock/latest/userguide/titan.html)
- [Amazon Aurora pgvector](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/vector.html)
