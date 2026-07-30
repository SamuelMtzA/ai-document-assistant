"""
Integration Tests for API Endpoints

These tests verify the API endpoints work correctly end-to-end.

For SDETs - Testing Strategy:
- Use httpx.TestClient (or pytest-asyncio for async)
- Test actual HTTP request/response cycle
- May need to mock external services (Azure OpenAI)
"""

import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import RetrievedChunk


class TestHealthEndpoint:
    """Test suite for health check endpoint"""

    @pytest.fixture
    def client(self):
        """Create test client"""
        return TestClient(app)

    def test_health_check_returns_healthy(self, client):
        """
        Happy path: Health check returns healthy status
        """
        response = client.get("/health")

        assert response.status_code == 200
        assert response.json()["status"] == "healthy"

    def test_health_check_includes_service_name(self, client):
        """
        Happy path: Response includes service name
        """
        response = client.get("/health")

        assert "service" in response.json()
        assert "ai-document-assistant" in response.json()["service"]


class TestDocumentUploadEndpoint:
    """Test suite for document upload endpoint"""

    @pytest.fixture
    def client(self):
        """Create test client"""
        return TestClient(app)

    @pytest.fixture
    def mock_pdf_service(self):
        """Mock PDF service for testing"""
        with patch('app.main.app.state.pdf_service') as mock:
            mock.extract_text.return_value = [
                MagicMock(page_number=1, text="Test content")
            ]
            mock.create_chunks.return_value = [
                MagicMock(
                    chunk_id="chunk_001",
                    text="Test content",
                    page_number=1,
                    chunk_index=0
                )
            ]
            yield mock

    @pytest.fixture
    def mock_vector_store(self):
        """Mock vector store for testing"""
        with patch('app.main.app.state.vector_store') as mock:
            mock.add_document.return_value = "test-doc-id"
            yield mock

    def test_upload_without_file_returns_422(self, client):
        """
        Negative: Missing file returns 422
        """
        response = client.post("/api/documents/upload")

        assert response.status_code == 422  # Validation error

    def test_upload_with_mocked_services(self, client, mock_pdf_service, mock_vector_store):
        """
        Happy path: Upload with mocked services
        """
        # Create a fake PDF file
        pdf_content = b"%PDF-1.4 fake pdf content"

        response = client.post(
            "/api/documents/upload",
            files={"file": ("test.pdf", pdf_content, "application/pdf")},
        )

        # Should succeed with mocked response
        assert response.status_code == 200
        data = response.json()
        assert "document_id" in data
        assert data["filename"] == "test.pdf"


class TestDocumentQueryEndpoint:
    """Test suite for query endpoint"""

    @pytest.fixture
    def client(self):
        """Create test client"""
        return TestClient(app)

    @pytest.fixture
    def mock_services(self):
        """Mock all AI services"""
        with patch('app.main.app.state') as mock_state:
            # Mock retriever
            mock_state.retriever = MagicMock()
            mock_state.retriever.retrieve.return_value = [
                RetrievedChunk(
                    chunk_id="chunk_001",
                    text="Amazon was founded by Jeff Bezos.",
                    page_number=3,
                    similarity_score=0.94,
                )
            ]

            # Mock prompt builder
            mock_state.prompt_builder = MagicMock()
            mock_state.prompt_builder.build.return_value = "Test prompt"
            mock_state.prompt_builder.format_citations.return_value = []

            # Mock LLM
            mock_state.llm_service = MagicMock()
            mock_state.llm_service.generate.return_value = "Jeff Bezos founded Amazon."

            yield mock_state

    def test_query_without_body_returns_422(self, client):
        """
        Negative: Missing request body returns 422
        """
        response = client.post("/api/documents/query")

        assert response.status_code == 422

    def test_query_with_empty_question_returns_422(self, client):
        """
        Negative: Empty question returns 422
        """
        response = client.post(
            "/api/documents/query",
            json={"question": ""},
        )

        assert response.status_code == 422

    def test_query_with_mocked_services(self, client, mock_services):
        """
        Happy path: Query with mocked services
        """
        response = client.post(
            "/api/documents/query",
            json={"question": "Who founded Amazon?"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        assert "sources" in data


# SDET PERSPECTIVE - API TEST CHECKLIST
"""
What SDETs should test in API endpoints:

HEALTH ENDPOINT:
✓ Happy: Returns 200 with healthy status
✓ Content-Type is JSON

UPLOAD ENDPOINT:
✓ Happy: Valid PDF uploads successfully
✓ Happy: Returns document_id, page_count, chunk_count
✓ Negative: Non-PDF file returns 400
✓ Negative: Missing file returns 422
✓ Negative: File too large returns 413
✓ Negative: Corrupted PDF handled gracefully
✓ Performance: Large file doesn't timeout

QUERY ENDPOINT:
✓ Happy: Valid question returns answer
✓ Happy: Answer includes citations
✓ Happy: Sources list populated
✓ Negative: Empty question returns 422
✓ Negative: Question too long handled
✓ Negative: Missing document handled

STATUS ENDPOINT:
✓ Happy: Valid document_id returns status
✓ Negative: Invalid document_id returns 404

DELETE ENDPOINT:
✓ Happy: Valid document_id deletes successfully
✓ Negative: Invalid document_id returns 404

SECURITY:
✓ SQL injection in parameters handled
✓ XSS in responses sanitized
✓ Rate limiting in place

REGRESSION:
✓ Previous functionality still works
✓ Error messages unchanged
"""
