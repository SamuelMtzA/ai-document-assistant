"""
PDF Processing Service

This service handles:
1. Reading PDF files
2. Extracting text from each page
3. Splitting text into chunks

IMPORTANT CONCEPT: WHAT IS A PDF?
==================================
PDF (Portable Document Format) is a file format that PRESERVES formatting.
Unlike a text file, a PDF can contain:
- Images
- Multiple fonts
- Complex layouts (columns, tables)
- Embedded images of text (scanned documents)

This makes PDF parsing CHALLENGING because:
- Text might be spread across multiple zones on a page
- Scanned PDFs are images, not text (OCR needed)
- Tables might not have clear text boundaries

REAL-WORLD ANALOGY:
Think of a PDF like a photo of a document vs a text file like the actual document text.
You can read the photo, but extracting the exact text is harder.
"""

import io
import logging
import uuid
from typing import List, Tuple, Union
import fitz  # PyMuPDF

from app.config import settings
from app.models.schemas import PageContent, ChunkInfo

logger = logging.getLogger(__name__)


class PDFService:
    """
    Service for PDF text extraction and chunking.

    Key responsibilities:
    1. Open and read PDF files
    2. Extract text page by page
    3. Split large texts into manageable chunks

    DESIGN DECISIONS:
    - Why async? PDF processing can be slow for large files
    - Why return pages separately? Preserves page-level metadata
    - Why chunk after extraction? Separation of concerns
    """

    def __init__(self):
        self.chunk_size = settings.CHUNK_SIZE
        self.chunk_overlap = settings.CHUNK_OVERLAP

    async def extract_text(
        self, file_content: Union[io.BytesIO, str], filename: str
    ) -> List[PageContent]:
        """
        Extract text content from a PDF file.

        IMPORTANT CONCEPT: TEXT EXTRACTION
        ===================================
        This converts the PDF's internal structure into plain text.

        PyMuPDF (fitz) works by:
        1. Opening the PDF document
        2. Iterating through each page
        3. Extracting text blocks from each page
        4. Preserving reading order when possible

        Args:
            file_content: Either bytes (uploaded file) or file path
            filename: Original filename for logging

        Returns:
            List of PageContent objects, each containing page number and text

        For SDETs - What could go wrong:
        - Password-protected PDFs: Need password or will raise exception
        - Corrupted PDFs: PyMuPDF handles most, but some will fail
        - Scanned/image PDFs: No text to extract (empty result)
        - PDFs with non-UTF8 encoding: May throw encoding errors
        """
        logger.info(f"Extracting text from PDF: {filename}")

        pages: List[PageContent] = []

        try:
            # Open PDF from bytes or file path
            # Handle BytesIO, SpooledTemporaryFile (FastAPI UploadFile), and file paths
            if isinstance(file_content, io.BytesIO):
                doc = fitz.open(stream=file_content.read(), filetype="pdf")
            elif hasattr(file_content, 'read'):
                # File-like object (SpooledTemporaryFile from FastAPI UploadFile)
                file_content.seek(0)  # Reset to beginning
                doc = fitz.open(stream=file_content.read(), filetype="pdf")
            else:
                # String file path
                doc = fitz.open(file_content)

            # Iterate through each page
            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text()

                pages.append(PageContent(
                    page_number=page_num + 1,  # 1-based for humans
                    text=text.strip(),
                ))

                logger.debug(
                    f"Extracted page {page_num + 1}: {len(text)} characters"
                )

            doc.close()
            logger.info(f"Successfully extracted {len(pages)} pages from {filename}")

        except Exception as e:
            logger.error(f"Error extracting text from PDF: {str(e)}")
            raise PDFProcessingError(f"Failed to extract text: {str(e)}") from e

        return pages

    def create_chunks(self, pages: List[PageContent]) -> List[ChunkInfo]:
        """
        Split document text into overlapping chunks.

        IMPORTANT CONCEPT: CHUNKING
        ===========================
        Why do we split documents into chunks?

        Real-world analogy: If you need to find a specific recipe in a cookbook,
        you'd mark specific pages rather than keeping the whole book open.

        Technical reasons:
        1. LLM CONTEXT WINDOWS are limited
           - GPT-4o supports 128k tokens max
           - We need room for: system prompt + context + question + answer
           - Each chunk should be small enough to fit many in context

        2. PRECISION in retrieval
           - Smaller chunks = more specific search results
           - If a chunk is too large, irrelevant text dilutes relevance

        3. CITATION ACCURACY
           - Smaller chunks = more precise citations
           - "Page 5, chunk 3" is better than "Pages 3-7"

        Chunk size considerations:
        - Too small (<100 chars): Loses context, incoherent
        - Too large (>1000 chars): Dilutes relevance, wastes context
        - Optimal: 300-500 characters for most use cases

        Chunk overlap:
        - Same concept as overlapping windowshades
        - Ensures context isn't lost at chunk boundaries
        - If a concept spans two chunks, overlap helps capture it

        Args:
            pages: List of extracted page contents

        Returns:
            List of ChunkInfo objects with unique IDs and positions
        """
        chunks: List[ChunkInfo] = []
        chunk_index = 0

        for page in pages:
            text = page.text

            # Skip empty pages
            if not text.strip():
                logger.debug(f"Skipping empty page {page.page_number}")
                continue

            # Split by character count with overlap
            start = 0
            while start < len(text):
                end = start + self.chunk_size

                # Get chunk text
                chunk_text = text[start:end]

                # Don't create chunks smaller than 50 chars (except at end)
                if len(chunk_text) >= 50 or start + len(chunk_text) >= len(text):
                    chunk_id = f"chunk_{uuid.uuid4().hex[:12]}"

                    chunks.append(ChunkInfo(
                        chunk_id=chunk_id,
                        text=chunk_text.strip(),
                        page_number=page.page_number,
                        chunk_index=chunk_index,
                    ))
                    chunk_index += 1

                # Move to next chunk position (with overlap)
                start += self.chunk_size - self.chunk_overlap

        logger.info(f"Created {len(chunks)} chunks from {len(pages)} pages")
        return chunks


class PDFProcessingError(Exception):
    """
    Custom exception for PDF processing errors.

    In traditional Java/Kotlin, this would be a custom RuntimeException.
    In Python, we just extend Exception.
    """
    pass
