"""
Unit Tests for PDF Service

These tests verify the PDF processing logic in isolation.

For SDETs - Testing Strategy:
- Mock file I/O (don't need actual PDF files)
- Test chunking logic with known inputs
- Test edge cases (empty pages, small files)
"""

import io
import pytest
from unittest.mock import MagicMock, patch

from app.services.pdf_service import PDFService, PDFProcessingError
from app.models.schemas import PageContent, ChunkInfo


class TestPDFService:
    """Test suite for PDFService"""

    @pytest.fixture
    def pdf_service(self):
        """Create a PDFService instance for testing"""
        return PDFService()

    @pytest.fixture
    def sample_pdf_content(self):
        """Mock PDF content that PyMuPDF would extract"""
        return [
            PageContent(page_number=1, text="Amazon was founded in 1994 by Jeff Bezos."),
            PageContent(page_number=2, text="The company started as an online bookstore."),
            PageContent(page_number=3, text="Today, Amazon is a global e-commerce giant."),
        ]

    # HAPPY PATH TESTS
    def test_create_chunks_from_pages(self, pdf_service, sample_pdf_content):
        """
        Happy path: Create chunks from multiple pages
        """
        chunks = pdf_service.create_chunks(sample_pdf_content)

        assert len(chunks) > 0
        assert all(isinstance(c, ChunkInfo) for c in chunks)
        assert all(c.page_number >= 1 for c in chunks)
        assert all(c.chunk_id.startswith("chunk_") for c in chunks)

    def test_chunks_have_sequential_index(self, pdf_service, sample_pdf_content):
        """
        Happy path: Chunks should have sequential indices
        """
        chunks = pdf_service.create_chunks(sample_pdf_content)

        indices = [c.chunk_index for c in chunks]
        assert indices == list(range(len(chunks)))

    def test_chunks_include_page_number(self, pdf_service, sample_pdf_content):
        """
        Happy path: Each chunk knows its source page
        """
        chunks = pdf_service.create_chunks(sample_pdf_content)

        page_numbers = [c.page_number for c in chunks]
        assert 1 in page_numbers  # At least one chunk from page 1
        assert 2 in page_numbers  # At least one chunk from page 2

    # NEGATIVE TESTS
    def test_empty_pages_list(self, pdf_service):
        """
        Negative: Empty pages should return empty chunks
        """
        chunks = pdf_service.create_chunks([])
        assert len(chunks) == 0

    def test_pages_with_empty_text(self, pdf_service):
        """
        Negative: Pages with only whitespace are skipped
        """
        pages = [
            PageContent(page_number=1, text=""),
            PageContent(page_number=2, text="   "),
            PageContent(page_number=3, text="Actual content"),
        ]

        chunks = pdf_service.create_chunks(pages)

        # Should only have content from page 3
        assert len(chunks) == 1
        assert chunks[0].text == "Actual content"

    # EDGE CASE TESTS
    def test_single_short_page(self, pdf_service):
        """
        Edge case: Single short page
        """
        pages = [PageContent(page_number=1, text="Hi")]
        chunks = pdf_service.create_chunks(pages)

        # Should still create a chunk
        assert len(chunks) == 1
        assert chunks[0].text == "Hi"

    def test_very_long_page(self, pdf_service):
        """
        Edge case: Very long page should create multiple chunks
        """
        long_text = "A" * 2000  # More than default chunk_size
        pages = [PageContent(page_number=1, text=long_text)]

        chunks = pdf_service.create_chunks(pages)

        # Should create multiple chunks due to length
        assert len(chunks) > 1

    def test_chunk_id_uniqueness(self, pdf_service, sample_pdf_content):
        """
        Edge case: All chunk IDs should be unique
        """
        chunks = pdf_service.create_chunks(sample_pdf_content)

        chunk_ids = [c.chunk_id for c in chunks]
        assert len(chunk_ids) == len(set(chunk_ids)), "Duplicate chunk IDs found"

    # PERFORMANCE TESTS
    @pytest.mark.performance
    def test_large_document_chunking_time(self, pdf_service):
        """
        Performance: Chunking 100 pages should complete quickly
        """
        import time

        pages = [
            PageContent(page_number=i, text=f"Page {i} content. " * 50)
            for i in range(1, 101)
        ]

        start = time.time()
        chunks = pdf_service.create_chunks(pages)
        elapsed = time.time() - start

        assert elapsed < 1.0, f"Chunking took {elapsed:.2f}s, expected < 1.0s"
        assert len(chunks) > 0

    # MOCKED INTEGRATION TEST (not hitting real PDF)
    def test_extract_with_mocked_pymupdf(self, pdf_service):
        """
        Test extraction with mocked PyMuPDF response
        """
        mock_pdf = MagicMock()
        mock_page = MagicMock()
        mock_page.get_text.return_value = "Mocked text content"

        mock_pdf.__len__ = MagicMock(return_value=1)
        mock_pdf.__getitem__.return_value = mock_page
        mock_pdf.close = MagicMock()

        with patch('app.services.pdf_service.fitz.open', return_value=mock_pdf):
            # Would need async support for this
            pass  # Skipped for now - async test requires more setup


# SDET PERSPECTIVE - TEST CATEGORIES
"""
What SDETs should test in PDF Service:

HAPPY PATH:
- Valid PDF uploads successfully
- All text extracted with correct page numbers
- Chunks are created correctly
- Empty pages handled gracefully

NEGATIVE TESTS:
- Corrupted PDF raises proper error
- Password-protected PDF handled
- Non-PDF file raises error
- Empty PDF handled

EDGE CASES:
- Single page PDF
- Very long pages (>10k characters)
- PDFs with special characters
- PDFs with images (no extractable text)

PERFORMANCE:
- Large PDF (500+ pages) processes within timeout
- Memory usage stays reasonable
- Concurrent uploads don't crash

SECURITY:
- Malformed PDF doesn't cause buffer overflow
- Path traversal in filename handled
- File size limits enforced
"""
