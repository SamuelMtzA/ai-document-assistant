"""
Unit Tests for Prompt Builder Service

These tests verify the prompt construction logic in isolation.

For SDETs - Testing Strategy:
- No external dependencies (mock LLM, mock vector store)
- Test prompt format consistency
- Test citation formatting
- Test edge cases (empty chunks, long text)
"""

import pytest

from app.services.prompt_builder import PromptBuilder
from app.models.schemas import RetrievedChunk


class TestPromptBuilder:
    """Test suite for PromptBuilder"""

    @pytest.fixture
    def prompt_builder(self):
        """Create a PromptBuilder instance for testing"""
        return PromptBuilder()

    @pytest.fixture
    def sample_chunks(self):
        """Create sample retrieved chunks for testing"""
        return [
            RetrievedChunk(
                chunk_id="chunk_001",
                text="Amazon was founded in 1994 by Jeff Bezos.",
                page_number=3,
                similarity_score=0.94,
            ),
            RetrievedChunk(
                chunk_id="chunk_002",
                text="Jeff Bezos is the founder of Amazon.",
                page_number=3,
                similarity_score=0.91,
            ),
        ]

    # HAPPY PATH TESTS
    def test_build_prompt_with_chunks(self, prompt_builder, sample_chunks):
        """
        Happy path: Build prompt with valid chunks
        """
        question = "Who founded Amazon?"
        prompt = prompt_builder.build(question, sample_chunks)

        assert question in prompt
        assert "Amazon was founded in 1994" in prompt
        assert "[Page 3]" in prompt
        assert prompt.startswith("You are a helpful AI assistant")

    def test_build_prompt_includes_system_prompt(self, prompt_builder, sample_chunks):
        """
        Happy path: System prompt is included
        """
        prompt = prompt_builder.build("Question?", sample_chunks)

        assert "ONLY use information from the provided context" in prompt
        assert "cite your sources" in prompt.lower()

    def test_format_citations(self, prompt_builder, sample_chunks):
        """
        Happy path: Citations formatted correctly
        """
        citations = prompt_builder.format_citations(sample_chunks)

        assert len(citations) == 2
        assert citations[0].page_number == 3
        assert citations[0].chunk_id == "chunk_001"
        assert len(citations[0].text_preview) <= 203  # 200 + "..."

    # NEGATIVE TESTS
    def test_empty_chunks_returns_no_context_prompt(self, prompt_builder):
        """
        Negative: No chunks should return prompt indicating no context
        """
        prompt = prompt_builder.build("Who founded Amazon?", [])

        # The implementation returns "No relevant information found"
        assert "relevant information" in prompt.lower() or "don't know" in prompt.lower()
        # Check that the context section doesn't contain citations
        assert "CONTEXT:" in prompt
        context_section = prompt.split("CONTEXT:")[1].split("Question:")[0]
        assert "[Page" not in context_section  # No page citations in empty context

    # EDGE CASE TESTS
    def test_single_chunk(self, prompt_builder):
        """
        Edge case: Only one chunk
        """
        chunks = [
            RetrievedChunk(
                chunk_id="chunk_001",
                text="Short text.",
                page_number=1,
                similarity_score=0.95,
            )
        ]

        prompt = prompt_builder.build("Question?", chunks)

        assert "[Page 1]" in prompt
        assert "Short text." in prompt

    def test_long_chunk_text(self, prompt_builder):
        """
        Edge case: Very long chunk text
        """
        chunks = [
            RetrievedChunk(
                chunk_id="chunk_001",
                text="A" * 1000,  # Long text
                page_number=1,
                similarity_score=0.95,
            )
        ]

        prompt = prompt_builder.build("Question?", chunks)

        # Should include the long text
        assert "A" * 1000 in prompt

    def test_citation_preview_truncation(self, prompt_builder):
        """
        Edge case: Citation preview truncates long text
        """
        # Text is exactly 201 characters (longer than 200)
        long_text = "A" * 201

        chunks = [
            RetrievedChunk(
                chunk_id="chunk_001",
                text=long_text,
                page_number=1,
                similarity_score=0.95,
            )
        ]

        citations = prompt_builder.format_citations(chunks)

        # Should be truncated to 200 chars + "..."
        assert len(citations[0].text_preview) == 203  # 200 + "..."
        assert citations[0].text_preview.endswith("...")

    # FORMAT TESTS
    def test_page_numbers_in_prompt(self, prompt_builder, sample_chunks):
        """
        Format: Page numbers appear in prompt for each chunk
        """
        prompt = prompt_builder.build("Question?", sample_chunks)

        # Each chunk should be cited with page number
        assert "[Page 3]" in prompt

    def test_chunks_separated_in_prompt(self, prompt_builder, sample_chunks):
        """
        Format: Chunks are clearly separated
        """
        prompt = prompt_builder.build("Question?", sample_chunks)

        # Should have some separator between chunks
        assert "---" in prompt or "\n\n" in prompt


# SDET PERSPECTIVE - TEST CATEGORIES
"""
What SDETs should test in Prompt Builder:

HAPPY PATH:
- Valid chunks create proper prompt format
- System instructions present
- Citations formatted correctly
- Question appears in prompt

NEGATIVE TESTS:
- Empty chunk list handled gracefully
- Empty question handled
- Very long chunks don't break format

FORMAT TESTS:
- Page citations present
- Chunk separation visible
- System prompt complete
- User question included

SECURITY TESTS (Prompt Injection):
- User tries to inject system prompt in question
- User tries to override rules
- Malicious content in chunks escaped

PERFORMANCE:
- Very long prompts don't cause issues
- Many chunks still format correctly

REGRESSION:
- Prompt format unchanged after code changes
- Citation format consistent
"""
