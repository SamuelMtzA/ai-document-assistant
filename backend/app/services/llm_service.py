"""
LLM Service (Azure AI Foundry)

This service generates responses using the Azure OpenAI API.

IMPORTANT CONCEPT: WHAT IS AN LLM?
==================================
Large Language Model (LLM) is a deep learning model trained on
massive amounts of text to generate human-like responses.

Examples:
- GPT-4o (OpenAI/Azure)
- Claude 3.5 (Anthropic)
- Llama 3 (Meta)
- Titan (Amazon)

HOW LLMS WORK:
==============
1. Input: Text is converted to tokens (word pieces)
   - "Hello world" → [15496, 1917]

2. Processing: Transformer neural network
   - Each token attends to all other tokens
   - Learns patterns, relationships, facts

3. Output: Probability distribution over next token
   - P("Hi") = 0.01
   - P("Hello") = 0.94  ← Most likely
   - P("Goodbye") = 0.001

4. Sampling: Pick next token based on probabilities
   - Temperature = 0: Always pick highest probability (deterministic)
   - Temperature = 1: Random according to probabilities (creative)
   - Temperature > 1: More random (chaotic)

REAL-WORLD ANALOGY: Autocomplete on Steroids
===========================================
- Phone autocomplete: Predicts next word
- LLM: Predicts entire paragraphs, code, etc.
- Both use probability distributions over language

WHY USE AZURE AI FOUNDRY?
=========================
- Enterprise security and compliance
- Managed service (no infrastructure to manage)
- Integration with other Azure services
- Same API as OpenAI (easy to switch)

For SDETs: Think of LLM as a super-powered autocomplete API.
"""

import logging
from openai import AzureOpenAI

from app.config import settings

logger = logging.getLogger(__name__)


class LLMService:
    """
    Service for generating LLM responses using Azure OpenAI.

    This is the "Generation" part of RAG:
    - Input: Prompt (with retrieved context)
    - Output: Answer (based on context)

    Key parameters:
    - temperature: Controls randomness (0 = deterministic)
    - max_tokens: Limits response length
    - top_p: Alternative to temperature for controlling diversity
    """

    def __init__(self):
        """
        Initialize Azure OpenAI client.

        Note on Azure OpenAI vs OpenAI:
        - Same underlying models (GPT-4o, etc.)
        - Same API structure
        - Different endpoints and authentication
        - Azure provides enterprise features
        """
        self.client = AzureOpenAI(
            api_key=settings.AZURE_OPENAI_API_KEY,
            api_version=settings.AZURE_OPENAI_API_VERSION,
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
        )
        self.model = settings.AZURE_OPENAI_DEPLOYMENT
        self.temperature = settings.LLM_TEMPERATURE
        self.max_tokens = settings.LLM_MAX_TOKENS

        logger.info(f"Initialized LLMService with model: {self.model}")

    def generate(self, prompt: str) -> str:
        """
        Generate a response from the LLM.

        IMPORTANT CONCEPT: HOW TEXT GENERATION WORKS
        ============================================
        1. Tokenization:
           "Who founded Amazon?" → [2061, 13171, 14613, 4209, 2572]

        2. Forward Pass:
           Neural network processes all tokens
           Creates "attention" between related tokens

        3. Probability Distribution:
           For each position, calculate P(token | context)
           "founded" follows "Who" with high probability

        4. Sampling:
           - temperature=0: Always pick argmax
           - temperature>0: Random according to distribution

        5. Decoding:
           Repeat until [EOS] (end of sequence) or max_tokens

        Args:
            prompt: Complete prompt with system + context + question

        Returns:
            Generated text response

        For SDETs - What could go wrong:
        - Prompt too long → exceeds context window (8192 tokens for gpt-4o-mini)
        - Empty prompt → API error
        - Invalid API key → 401 error
        - Rate limiting → 429 error
        - Timeout → request fails
        """
        try:
            logger.debug(f"Generating response (prompt: {len(prompt)} chars)")

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful assistant that provides accurate, grounded responses."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )

            answer = response.choices[0].message.content

            # Log token usage for monitoring
            if hasattr(response, 'usage'):
                logger.info(
                    f"LLM response: {response.usage.prompt_tokens} prompt tokens, "
                    f"{response.usage.completion_tokens} completion tokens"
                )

            return answer

        except Exception as e:
            logger.error(f"Error generating LLM response: {str(e)}")
            raise LLMError(f"Failed to generate response: {str(e)}") from e


class LLMError(Exception):
    """
    Custom exception for LLM generation errors.

    Common errors:
    - AuthenticationError: Invalid API key
    - RateLimitError: Too many requests
    - APIResponseValidationError: Invalid response format
    - APIConnectionError: Network issues
    - Timeout: Request timed out
    """
    pass
