"""
Prompt Builder Service

This service constructs prompts for the LLM using retrieved context.

IMPORTANT CONCEPT: PROMPT ENGINEERING
====================================
A "prompt" is the input we send to the LLM. Prompt engineering
is the practice of crafting effective prompts to get desired outputs.

In RAG, our prompt includes:
1. System instructions (what the LLM should do)
2. Retrieved context (the information to answer from)
3. User question (what we want to know)

REAL-WORLD ANALOGY: Taking an Open-Book Exam
============================================
Traditional LLM (no retrieval):
  Student: Memorized everything, answers from memory
  Problem: Might hallucinate (remember incorrectly)

RAG (with retrieval):
  Student: Has textbook open, can only use textbook content
  Benefits:
    - More accurate (based on actual text)
    - Can cite specific pages
    - Less likely to hallucinate

SYSTEM PROMPT DESIGN:
=====================
The system prompt tells the LLM:
1. WHO it is (helpful assistant)
2. WHAT to do (answer based on context only)
3. HOW to behave (cite sources, say if unknown)

WHY THESE RULES MATTER:

Rule: "Only use information from the provided context"
  Purpose: Prevents hallucination, grounds response
  Without: LLM might add info from training data
  Result: Answer is grounded in document

Rule: "Cite your sources using [Page X] notation"
  Purpose: Transparency, verifiability
  Without: User can't verify claims
  Result: Trustworthy answers

Rule: "If the context doesn't contain the answer, say 'I don't know'"
  Purpose: Prevents confident hallucinations
  Without: LLM might make up answers
  Result: Honest "I don't know" when appropriate
"""

import logging
from typing import List

from app.models.schemas import RetrievedChunk, Citation

logger = logging.getLogger(__name__)


class PromptBuilder:
    """
    Builds prompts for the LLM with retrieved context.

    This is a CRITICAL component in RAG systems because:
    1. The prompt determines how well the LLM uses the context
    2. Good prompts reduce hallucinations
    3. Good prompts enable accurate citations

    Design decisions:
    - Template-based for consistency
    - Separates system, context, and user input
    - Formats citations clearly
    """

    # System prompt template
    # This defines the LLM's behavior for every query
    SYSTEM_PROMPT = """You are a helpful AI assistant that answers questions based ONLY on the provided context from documents.

IMPORTANT RULES:
1. ONLY use information from the provided context to answer questions
2. If the context doesn't contain the answer, clearly state "I don't know" or "The document doesn't contain this information"
3. NEVER make up facts or add information not present in the context
4. ALWAYS cite your sources using [Page X] notation where X is the page number from the context
5. Be concise but complete - provide enough detail to answer the question

RESPONSE FORMAT:
- Answer the question directly
- Include citations in the format [Page X] for each claim
- If multiple sources support the answer, cite all relevant pages
- End with a brief summary of your sources

"""

    def build(self, question: str, chunks: List[RetrievedChunk]) -> str:
        """
        Build a complete prompt with context.

        IMPORTANT CONCEPT: CONTEXT WINDOW
        ==================================
        The context window is the LLM's "working memory" - the maximum
        amount of text it can process at once.

        Example with GPT-4o-mini:
        - Context window: 128,000 tokens
        - System prompt: ~500 tokens
        - Each chunk: ~150 tokens
        - Question: ~50 tokens
        - Answer: ~300 tokens
        - Remaining for context: ~126,700 tokens

        This means we can include many chunks in the context!

        CHUNKING STRATEGY:
        If each chunk is ~150 tokens (~600 characters):
        - 1000 chunks = 150,000 tokens (too many!)
        - 200 chunks = 30,000 tokens (fits easily)

        Args:
            question: User's question
            chunks: Retrieved chunks to include as context

        Returns:
            Complete prompt string ready for LLM
        """
        if not chunks:
            # No context - return prompt that forces "I don't know"
            return f"""{self.SYSTEM_PROMPT}

CONTEXT:
No relevant information found in the document.

Question: {question}

Answer:"""

        # Build context from chunks
        context_parts = []
        for i, chunk in enumerate(chunks, 1):
            # Format each chunk with page reference
            context_parts.append(
                f"[Page {chunk.page_number}] {chunk.text}"
            )

        # Join chunks with separator
        context = "\n\n---\n\n".join(context_parts)

        # Build complete prompt
        prompt = f"""{self.SYSTEM_PROMPT}

CONTEXT:
{context}

---

Question: {question}

Answer:"""

        logger.debug(f"Built prompt with {len(chunks)} chunks, {len(prompt)} characters")
        return prompt

    def format_citations(self, chunks: List[RetrievedChunk]) -> List[Citation]:
        """
        Format citations from retrieved chunks.

        IMPORTANT CONCEPT: CITATIONS
        ============================
        Citations serve multiple purposes:
        1. Transparency: Users know where information came from
        2. Verifiability: Users can check the source
        3. Trust: Builds confidence in the answer

        Citation formats vary:
        - [Page 3]
        - (Source: page 3)
        - ^3 (superscript)

        We use [Page X] as it's clear and common.

        Args:
            chunks: Retrieved chunks

        Returns:
            List of Citation objects with formatted preview
        """
        citations = []

        for chunk in chunks:
            # Create text preview (first 200 chars)
            text_preview = chunk.text[:200]
            if len(chunk.text) > 200:
                text_preview += "..."

            citations.append(Citation(
                chunk_id=chunk.chunk_id,
                page_number=chunk.page_number,
                text_preview=text_preview,
            ))

        logger.debug(f"Formatted {len(citations)} citations")
        return citations
