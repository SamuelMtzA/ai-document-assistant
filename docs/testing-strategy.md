# Testing Strategy

## Overview

This document outlines the testing strategy for the AI Document Assistant application, with a focus on RAG-specific challenges and SDET best practices.

## Testing Pyramid

```
                    ┌───────────┐
                    │    E2E    │  ← Playwright
                    │   Tests   │    Full workflow
                    └───────────┘
                    ┌───────────┐
                    │Integration│  ← Pytest + FastAPI
                    │   Tests   │    API + Services
                    └───────────┘
                    ┌───────────┐
                    │Unit Tests │  ← Pytest
                    │           │    Components
                    └───────────┘
                    ┌───────────┐
                    │   Mocks   │  ← unittest.mock
                    │           │    External APIs
                    └───────────┘
```

## Test Categories

### 1. Unit Tests

Test individual components in isolation.

#### PDF Service Tests

```python
# tests/unit/test_pdf_service.py

class TestPDFService:
    """Unit tests for PDF processing"""

    def test_extract_text_from_valid_pdf(self, sample_pdf_path):
        """Happy path: extract text successfully"""
        service = PDFService()
        result = service.extract_text(sample_pdf_path)

        assert len(result.pages) > 0
        assert result.pages[0].text.startswith("Amazon")

    def test_raises_error_for_corrupted_pdf(self, corrupted_pdf_path):
        """Negative: handle corrupted file"""
        service = PDFService()

        with pytest.raises(PDFProcessingError):
            service.extract_text(corrupted_pdf_path)

    def test_empty_pdf_returns_empty_pages(self, empty_pdf_path):
        """Edge case: empty document"""
        service = PDFService()
        result = service.extract_text(empty_pdf_path)

        assert len(result.pages) == 0
```

#### Embedding Service Tests

```python
# tests/unit/test_embedding_service.py

class TestEmbeddingService:
    """Unit tests for embedding generation"""

    def test_embed_text_returns_vector(self):
        """Happy path: generates valid vector"""
        service = EmbeddingService()
        result = service.embed_text("Who founded Amazon?")

        assert isinstance(result, list)
        assert len(result) == 512  # dimensions
        assert all(isinstance(x, float) for x in result)

    def test_same_text_returns_same_embedding(self):
        """Consistency: deterministic with temp=0"""
        service = EmbeddingService()
        result1 = service.embed_text("Amazon")
        result2 = service.embed_text("Amazon")

        assert result1 == result2

    def test_empty_string_raises_error(self):
        """Negative: empty input handled"""
        service = EmbeddingService()

        with pytest.raises(EmbeddingError):
            service.embed_text("")
```

#### Prompt Builder Tests

```python
# tests/unit/test_prompt_builder.py

class TestPromptBuilder:
    """Unit tests for prompt construction"""

    def test_build_prompt_includes_chunks(self, sample_chunks):
        """Happy path: chunks included"""
        builder = PromptBuilder()
        prompt = builder.build("Who founded Amazon?", sample_chunks)

        assert "Who founded Amazon?" in prompt
        assert "Amazon was founded" in prompt
        assert "[Page 3]" in prompt

    def test_empty_chunks_returns_dont_know_prompt(self):
        """Negative: no context forces 'I don't know'"""
        builder = PromptBuilder()
        prompt = builder.build("Question?", [])

        assert "don't know" in prompt.lower()
```

### 2. Integration Tests

Test API endpoints with mocked external services.

```python
# tests/integration/test_api.py

class TestDocumentUploadEndpoint:
    """Integration tests for document upload"""

    @pytest.fixture
    def client(self):
        return TestClient(app)

    def test_upload_valid_pdf(self, client, mock_services):
        """Happy path: valid PDF uploads"""
        pdf_content = b"%PDF-1.4 fake pdf"

        response = client.post(
            "/api/documents/upload",
            files={"file": ("test.pdf", pdf_content, "application/pdf")}
        )

        assert response.status_code == 200
        data = response.json()
        assert "document_id" in data
        assert data["status"] == "indexed"

    def test_upload_non_pdf_returns_400(self, client):
        """Negative: wrong file type"""
        response = client.post(
            "/api/documents/upload",
            files={"file": ("test.txt", b"not a pdf", "text/plain")}
        )

        assert response.status_code == 400
        assert "PDF" in response.json()["detail"]["message"]

    def test_upload_large_file_returns_413(self, client):
        """Negative: file size limit"""
        large_content = b"x" * (11 * 1024 * 1024)  # 11MB

        response = client.post(
            "/api/documents/upload",
            files={"file": ("large.pdf", large_content, "application/pdf")}
        )

        assert response.status_code == 413
```

### 3. E2E Tests (Playwright)

Test complete user workflows in a browser.

```typescript
// tests/app.spec.ts

test('complete RAG workflow', async ({ page }) => {
  // 1. Upload PDF
  await page.goto('/');
  await page.setInputFiles('input[type="file"]', 'test.pdf');
  await page.click('button:has-text("Upload and Index")');

  // 2. Wait for indexing
  await expect(page.locator('.status-card')).toContainText('indexed', {
    timeout: 30000
  });

  // 3. Ask question
  await page.fill('input[placeholder*="question"]', 'What is this about?');
  await page.click('button:has-text("Ask")');

  // 4. Verify answer
  await expect(page.locator('.chat-message')).toBeVisible({ timeout: 60000 });
  await expect(page.locator('.message-answer')).not.toBeEmpty();

  // 5. Verify citations
  await expect(page.locator('.citation')).toHaveCount({ minimum: 1 });
});
```

## RAG-Specific Testing Challenges

### 1. Testing Retrieval Quality

```python
# How do you test if the right chunks are retrieved?

class TestRetrievalQuality:
    """Test retrieval accuracy"""

    def test_finds_answering_chunks(self, indexed_document):
        """
        Given a document about Amazon,
        when asking "Who founded Amazon?",
        then retrieved chunks should contain "Jeff Bezos"
        """
        chunks = retriever.retrieve("Who founded Amazon?")

        # At least one chunk should mention the founder
        assert any("Jeff Bezos" in c.text for c in chunks)
        # Top chunk should have high similarity
        assert chunks[0].similarity_score > 0.8

    def test_ignores_irrelevant_chunks(self, indexed_document):
        """Irrelevant queries should return low-similarity results"""
        chunks = retriever.retrieve("What is Python programming?")

        # All scores should be low for irrelevant query
        assert all(c.similarity_score < 0.6 for c in chunks)
```

### 2. Testing Hallucination Prevention

```python
# How do you test that LLM doesn't hallucinate?

class TestHallucinationPrevention:
    """Test that LLM only uses retrieved context"""

    def test_answers_from_context(self, indexed_document, mock_llm):
        """LLM should answer based on context"""
        response = query("What year was Amazon founded?")

        # Check that LLM was called with context containing the answer
        call_args = mock_llm.generate.call_args
        prompt = call_args[0][0]

        assert "founded in 1994" in mock_llm_response  # Context had this

    def test_does_not_know_unrelated_facts(self, indexed_document, mock_llm):
        """LLM should say 'I don't know' for unknown topics"""
        response = query("What is the meaning of life?")

        # Should either be empty or say "don't know"
        assert "don't know" in response.answer.lower() or response.answer == ""
```

### 3. Testing Citation Accuracy

```python
class TestCitationAccuracy:
    """Test that citations match retrieved chunks"""

    def test_citations_match_sources(self, mock_chunks):
        """Citations should reference actual retrieved chunks"""
        citations = prompt_builder.format_citations(mock_chunks)

        for citation, chunk in zip(citations, mock_chunks):
            assert citation.chunk_id == chunk.chunk_id
            assert citation.page_number == chunk.page_number
            assert citation.text_preview in chunk.text
```

## Performance Testing

### Load Testing

```python
# tests/performance/test_load.py

class TestPerformance:
    """Performance tests for RAG pipeline"""

    @pytest.mark.performance
    def test_pdf_processing_time(self, large_pdf_path):
        """Large PDF should process within timeout"""
        service = PDFService()
        start = time.time()

        pages = service.extract_text(large_pdf_path)
        chunks = service.create_chunks(pages)

        elapsed = time.time() - start
        assert elapsed < 60, f"Processing took {elapsed}s, expected < 60s"

    @pytest.mark.performance
    def test_embedding_latency(self):
        """Embedding generation should be fast"""
        service = EmbeddingService()

        start = time.time()
        service.embed_batch(["text"] * 100)
        elapsed = time.time() - start

        assert elapsed < 5, f"100 embeddings took {elapsed}s, expected < 5s"

    @pytest.mark.performance
    def test_retrieval_latency(self, indexed_collection):
        """Similarity search should be fast"""
        start = time.time()

        chunks = vector_store.similarity_search("query", top_k=10)

        elapsed = time.time() - start
        assert elapsed < 0.1, f"Search took {elapsed}s, expected < 100ms"
```

## Security Testing

### Input Validation

```python
class TestSecurity:
    """Security tests"""

    def test_pdf_injection_handled(self, malicious_pdf):
        """Malicious PDF content sanitized"""
        response = client.post(
            "/api/documents/upload",
            files={"file": ("malicious.pdf", malicious_pdf, "application/pdf")}
        )

        # Should either reject or sanitize
        assert response.status_code in [200, 400]

    def test_long_question_truncated(self, long_question):
        """Very long input handled"""
        response = client.post(
            "/api/documents/query",
            json={"question": "a" * 10000}
        )

        # Should either truncate or return 422
        assert response.status_code in [200, 422]

    def test_rate_limiting(self):
        """API should rate limit excessive requests"""
        # Make 100 rapid requests
        for _ in range(100):
            client.post("/api/documents/query", json={"question": "test?"})

        # 101st request should be rate limited
        response = client.post("/api/documents/query", json={"question": "test?"})
        assert response.status_code == 429
```

## Test Fixtures

```python
# tests/conftest.py

import pytest
from unittest.mock import MagicMock

@pytest.fixture
def sample_pdf_path():
    """Path to a sample PDF for testing"""
    return "./tests/fixtures/sample.pdf"

@pytest.fixture
def mock_embedding_service():
    """Mock embedding service for unit tests"""
    mock = MagicMock()
    mock.embed_text.return_value = [0.1] * 512
    mock.embed_batch.return_value = [[0.1] * 512] * 10
    return mock

@pytest.fixture
def mock_llm_service():
    """Mock LLM service for integration tests"""
    mock = MagicMock()
    mock.generate.return_value = "Jeff Bezos founded Amazon in 1994 [Page 3]."
    return mock

@pytest.fixture
def indexed_document(vector_store, sample_chunks):
    """Document already indexed in vector store"""
    return vector_store.add_document(sample_chunks, "sample.pdf")
```

## Continuous Integration

```yaml
# .github/workflows/test.yml

name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Run unit tests
        run: pytest tests/unit -v

      - name: Run integration tests
        run: pytest tests/integration -v

      - name: Run with coverage
        run: pytest --cov=app tests/

  e2e:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v4

      - name: Set up Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '20'

      - name: Install dependencies
        run: npm ci

      - name: Install Playwright
        run: npx playwright install

      - name: Run E2E tests
        run: npx playwright test
```

## Interview Questions

**Q: How do you test AI/LLM outputs?**
A: AI outputs are inherently non-deterministic, so we test: (1) Input-output contracts (format, length), (2) Grounding in context (citations match chunks), (3) Hallucination prevention (unrelated queries return "I don't know"), (4) Golden dataset comparison for known inputs.

**Q: What is LLM-as-Judge testing?**
A: Using another LLM to evaluate response quality, helpfulness, and citation accuracy. Can automatically score responses against criteria without human evaluation.

**Q: How do you test retrieval quality?**
A: Use a labeled dataset with known relevant chunks. Measure recall@k (did we find the right chunks in top-k) and precision@k (are the top-k chunks relevant).

**Q: What are common bugs in RAG applications?**
A: (1) Chunking boundaries split words/meaning, (2) Wrong similarity thresholds miss relevant chunks, (3) Context overflow loses important information, (4) Citation mismatches between retrieved and cited text.
