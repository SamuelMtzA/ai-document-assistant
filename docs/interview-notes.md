# Interview Notes

## AI Engineering Interview Preparation

This document covers key interview questions and answers for AI engineering roles, specifically focused on RAG (Retrieval-Augmented Generation) systems.

---

## RAG Architecture Questions

### Q1: What is RAG and why do we need it?

**Answer:**
RAG (Retrieval-Augmented Generation) combines a retrieval system with an LLM to produce answers grounded in specific documents.

**Why we need RAG:**
1. **Reduces hallucinations**: LLM only answers from retrieved context
2. **Enables citations**: Users can verify claims
3. **Keeps knowledge current**: Retrieval is from up-to-date documents
4. **Cost-effective**: Cheaper than fine-tuning for knowledge tasks
5. **Traceable**: Can audit which documents informed an answer

**Without RAG:**
- LLM answers from training data (may be outdated)
- Cannot cite sources
- May hallucinate incorrect facts
- No way to verify claims

**With RAG:**
- LLM answers only from provided context
- Citations point to source documents
- Answers are grounded in actual data
- Users can fact-check

---

### Q2: Explain the RAG pipeline step by step.

**Answer:**

**Phase 1: Ingestion**
```
1. Upload PDF document
2. Extract text from PDF (PyMuPDF)
3. Split text into chunks (500 chars, 50 char overlap)
4. Generate embeddings for each chunk (text-embedding-3-small)
5. Store embeddings in vector database (ChromaDB)
```

**Phase 2: Query**
```
1. User asks question
2. Generate embedding for question
3. Search vector database for similar chunks (HNSW index)
4. Retrieve top-k relevant chunks
5. Build prompt with context (system + chunks + question)
6. Send to LLM (GPT-4o-mini)
7. Return answer with citations
```

---

### Q3: What is chunking and why is it important?

**Answer:**
Chunking is splitting documents into smaller pieces for embedding and retrieval.

**Why chunking matters:**
1. **LLM context limits**: Models have max token limits (e.g., 128k for GPT-4o)
2. **Precision**: Smaller chunks = more specific retrieval
3. **Relevance**: Large chunks dilute relevant information with noise
4. **Citation accuracy**: Smaller chunks = more precise citations

**Chunk size trade-offs:**
- Too small (<100 chars): Loses context, incoherent
- Too large (>1000 chars): Dilutes relevance, wastes context
- Optimal: 300-500 chars for most use cases

**Overlap:**
- Prevents context loss at boundaries
- If a concept spans chunks, overlap helps capture it
- Typical: 50 chars overlap

---

### Q4: What are embeddings and how do they work?

**Answer:**
Embeddings are dense vector representations of text where similar texts have similar vectors.

**How embeddings work:**
```
"Amazon was founded by Jeff Bezos"
    ↓ embedding model
[0.82, 0.35, -0.08, 0.12, ...]  (512 dimensions)

"Jeff Bezos founded Amazon"
    ↓ embedding model
[0.79, 0.38, -0.05, 0.15, ...]  (similar vector!)

"How to cook pasta"
    ↓ embedding model
[-0.21, 0.45, 0.67, -0.33, ...]  (different vector!)
```

**Similarity measurement:**
- Cosine similarity: angle between vectors (0-1, higher = more similar)
- Euclidean distance: straight-line distance (lower = more similar)

---

### Q5: How does vector similarity search work?

**Answer:**
Vector similarity search finds the closest vectors to a query vector using approximate nearest neighbor (ANN) algorithms.

**HNSW Algorithm (Hierarchical Navigable Small World):**
```
Level 2:    [A]─────[B]─────[C]    (fewer nodes, long jumps)
           /   \       |
Level 1: [D]──[E]──[F]──[G]──[H]   (more nodes, shorter jumps)
           |    |    |    |    |
Level 0: [I]──[J]──[K]──[L]──[M]──[N]  (most nodes, shortest jumps)

Query starts at top level, finds nearest neighbor,
then moves down levels refining the search.
```

**Why ANN instead of exact search?**
- Exact: O(n) - compare to every vector
- ANN: O(log n) - much faster for millions of vectors

---

### Q6: What is the difference between semantic search and keyword search?

**Answer:**

| Aspect | Keyword Search | Semantic Search |
|--------|---------------|-----------------|
| **Method** | Exact word/phrase match | Meaning similarity |
| **Query** | "Jeff Bezos company" | "Who founded Amazon?" |
| **SQL** | `WHERE text LIKE '%Jeff%'` | Vector similarity |
| **Synonyms** | Misses "Amazon's founder" | Finds it |
| **Typos** | Fails | Still works |
| **Context** | Ignores | Understands |

---

### Q7: How does prompt engineering help in RAG?

**Answer:**
Prompt engineering crafts inputs that guide the LLM to produce desired outputs.

**Key prompt components for RAG:**
```python
SYSTEM_PROMPT = """
You are a helpful AI assistant that answers questions
based ONLY on the provided context.

RULES:
1. Only use information from the provided context
2. If context doesn't contain answer, say "I don't know"
3. Always cite sources using [Page X]
"""
```

**Why these rules matter:**
- "Only use context" → Prevents hallucination
- "Say I don't know" → Honest when no answer available
- "Cite sources" → Enables verification

---

### Q8: What causes hallucinations in LLMs and how does RAG prevent them?

**Answer:**
Hallucinations occur when LLMs generate plausible but incorrect information.

**Causes:**
1. Training data contains biases/errors
2. Model has no grounding in facts
3. Ambiguous questions allow confabulation

**How RAG prevents hallucinations:**
```
Without RAG:
  Question: "Who founded Amazon?"
  Model: "Based on my training data..." (might be wrong/made up)

With RAG:
  Question: "Who founded Amazon?"
  Context: "[Page 3] Amazon was founded in 1994 by Jeff Bezos."
  Model: "According to the document, Jeff Bezos founded Amazon [Page 3]."
```

The model is constrained to only use provided context, so it cannot hallucinate facts not in the context.

---

### Q9: How would you scale a RAG application?

**Answer:**

**Horizontal Scaling:**
```
Load Balancer
     │
     ├── API Server 1 ── ChromaDB Cluster (sharded)
     ├── API Server 2 ── ChromaDB Cluster (sharded)
     └── API Server 3 ── ChromaDB Cluster (sharded)
```

**Scaling strategies:**

1. **Embeddings:**
   - Batch processing for bulk ingestion
   - Cache frequent queries
   - Use smaller/faster embedding models

2. **Vector Store:**
   - Shard vectors across databases
   - Use coarser similarity for pre-filtering
   - Add hybrid search (keyword + semantic)

3. **LLM:**
   - Cache frequent queries
   - Use smaller models for simple queries
   - Async processing for long documents

4. **Retrieval:**
   - Re-ranking for better precision
   - Hybrid search combining keyword + semantic
   - Ensemble retrievers

---

## System Design Questions

### Q10: Design a document question-answering system.

**High-level architecture:**
```
User Question
     │
     ▼
┌─────────────────┐
│  API Gateway    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  FastAPI        │
│  /query endpoint│
└────────┬────────┘
         │
         ▼
┌─────────────────┐     ┌─────────────────┐
│  Retriever      │────▶│  Vector Store   │
│                 │     │  (ChromaDB)     │
└────────┬────────┘     └─────────────────┘
         │
         ▼
┌─────────────────┐
│  Prompt Builder │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  LLM Service    │
│  (GPT-4o-mini)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Response       │
│  + Citations    │
└─────────────────┘
```

**Key components:**
1. API Gateway for auth/rate limiting
2. FastAPI for request handling
3. Vector store for similarity search
4. Prompt builder for context formatting
5. LLM for answer generation

---

## Testing Questions

### Q11: How do you test RAG system quality?

**Answer:**

**1. Retrieval Metrics:**
- **Recall@k**: Did we find the right chunks in top-k?
- **Precision@k**: Are the top-k chunks relevant?
- **MRR (Mean Reciprocal Rank)**: Where is the first relevant result?

**2. Answer Quality:**
- **Faithfulness**: Does answer match retrieved context?
- **Answer Relevance**: Does answer address the question?
- **Citation Accuracy**: Do citations match actual chunks?

**3. Human Evaluation:**
- Ground truth dataset
- Expert review
- User feedback

**4. Automated Testing:**
- Golden datasets with known answers
- LLM-as-Judge evaluation
- Regression tests for known queries

---

## Amazon Bedrock Questions

### Q12: How does Amazon Bedrock differ from Azure AI Foundry?

**Answer:**

| Aspect | Azure AI Foundry | Amazon Bedrock |
|--------|-----------------|----------------|
| **Models** | GPT-4, GPT-4o | Claude, Llama, Titan |
| **SDK** | OpenAI-compatible | boto3 / Bedrock SDK |
| **Auth** | API Key | AWS IAM |
| **API** | OpenAI format | Custom JSON format |

**Key differences:**
- Azure: OpenAI SDK, API key auth
- AWS: boto3, IAM roles, custom request format

---

### Q13: What is Amazon Titan Embeddings?

**Answer:**
Amazon Titan Embeddings is AWS's embedding model for converting text to vectors.

**Specifications:**
- Dimensions: 1536
- Model: amazon.titan-embed-text-v1
- Max input: 8,192 tokens

**Usage:**
```python
bedrock = boto3.client("bedrock-runtime")
response = bedrock.invoke_model(
    modelId="amazon.titan-embed-text-v1",
    body=json.dumps({"inputText": "Your text here"})
)
result = json.loads(response["body"].read().decode())
embedding = result["embedding"]
```

---

## Behavioral Questions

### Q14: Tell me about a challenging AI project you built.

**Framework:**
1. **Problem**: What challenge did you solve?
2. **Solution**: How did you approach it?
3. **Result**: What was the outcome?
4. **Learning**: What did you learn?

**Example:**
"I built a document Q&A system using RAG. The challenge was retrieval accuracy - the model kept missing relevant sections. I solved it by tuning chunk size, adding overlap, and implementing hybrid search. The result was 40% improvement in answer accuracy."

---

### Q15: How do you stay current with AI developments?

**Good answers:**
- Read arXiv papers (attention to new architectures)
- Follow researchers on Twitter/LinkedIn
- Build side projects to experiment
- Contribute to open source
- Attend conferences (NeurIPS, ICML, ACL)

---

## Code Review Questions

### Q16: What would you look for in a RAG code review?

**Checklist:**
1. **Chunking logic**: Appropriate size? Overlap preserved?
2. **Embedding dimensions**: Match model specification?
3. **Vector store indexing**: Correct similarity metric?
4. **Prompt injection prevention**: User input sanitized?
5. **Error handling**: Graceful degradation on failures?
6. **Context overflow**: Prompt size within limits?
7. **Citation tracking**: Chunks properly linked to citations?

---

## Common Mistakes to Avoid

1. **Ignoring chunk boundaries**: Splitting mid-sentence loses meaning
2. **Wrong similarity threshold**: Too high = empty results, too low = noise
3. **Not handling empty results**: LLM receives no context
4. **Prompt injection**: User input overriding system prompt
5. **Context overflow**: Exceeding LLM context window
6. **Caching ignored**: Same queries hit LLM repeatedly

---

## Whiteboard Coding

### Implement simple similarity search

```python
import numpy as np

def cosine_similarity(a: List[float], b: List[float]) -> float:
    """Calculate cosine similarity between two vectors."""
    a = np.array(a)
    b = np.array(b)
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

def find_similar(query_embedding: List[float],
                 documents: List[dict],
                 top_k: int = 5) -> List[dict]:
    """Find top-k similar documents."""
    scores = []
    for doc in documents:
        score = cosine_similarity(query_embedding, doc["embedding"])
        scores.append((score, doc))

    # Sort by score descending
    scores.sort(key=lambda x: x[0], reverse=True)
    return [doc for _, doc in scores[:top_k]]
```

---

## Questions to Ask the Interviewer

1. "What embedding model do you use and why?"
2. "How do you handle document updates/changes?"
3. "What's your approach to measuring quality?"
4. "How do you handle sensitive documents?"
5. "What's the biggest challenge in your RAG pipeline?"

---

## Further Reading

- [RAG Survey Paper](https://arxiv.org/abs/2312.10997)
- [HNSW Paper](https://arxiv.org/abs/1604.02982)
- [Prompt Engineering Guide](https://promptengineering.org/)
- [Amazon Bedrock Documentation](https://docs.aws.amazon.com/bedrock/)
