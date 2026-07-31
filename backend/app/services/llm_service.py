"""
LLM Service (Azure AI Foundry)

This service generates responses using the Azure AI Foundry API.

IMPORTANT CONCEPT: WHAT IS AN LLM?
===================================
Large Language Model (LLM) is a deep learning model trained on
massive amounts of text to generate human-like responses.

Examples:
- GPT-4o (OpenAI/Azure)
- Claude 3.5 (Anthropic)
- Llama 3 (Meta)
- Titan (Amazon)

HOW LLMS WORK:
===============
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

For SDETs: Think of LLM as a super-powered autocomplete API.
"""

import logging
from openai import AzureOpenAI

from app.config import settings

logger = logging.getLogger(__name__)


class LLMService:
    """
    Service for generating LLM responses using Azure AI Foundry.

    Uses the Azure AI Foundry Responses API (not the legacy Chat Completions API).

    This is the "Generation" part of RAG:
    - Input: Prompt (with retrieved context)
    - Output: Answer (based on context)

    Design: This service is abstracted from Azure.
    To swap to Amazon Bedrock, only change this file.
    """

    def __init__(self):
        """
        Initialize Azure AI Foundry client.
        """
        self.client = AzureOpenAI(
            api_key=settings.AZURE_OPENAI_API_KEY,
            api_version=settings.AZURE_OPENAI_API_VERSION,
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
        )
        self.chat_deployment = settings.AZURE_OPENAI_CHAT_DEPLOYMENT
        self.temperature = settings.LLM_TEMPERATURE
        self.max_tokens = settings.LLM_MAX_TOKENS

        logger.info(f"Initialized LLMService with chat deployment: {self.chat_deployment}")

    def generate(self, prompt: str) -> str:
        """
        Generate a response from the LLM.

        Uses Azure AI Foundry Responses API:
        https://learn.microsoft.com/azure/ai-services/openai/how-to/responses-api

        Args:
            prompt: Complete prompt with system + context + question

        Returns:
            Generated text response

        For SDETs - What could go wrong:
        - Prompt too long → exceeds context window
        - Empty prompt → API error
        - Invalid API key → 401 error
        - Rate limiting → 429 error
        - Timeout → request fails
        """
        try:
            logger.debug(f"Generating response (prompt: {len(prompt)} chars)")

            response = self.client.chat.completions.create(
                model=self.chat_deployment,
                messages=[
                    {"role": "user", "content": prompt}
                ],
            )

            answer = response.choices[0].message.content

            logger.info(f"LLM response generated: {len(answer)} chars")
            return answer

        except Exception as e:
            logger.error(f"Error generating LLM response: {str(e)}")
            raise LLMError(f"Failed to generate response: {str(e)}") from e

    def health_check(self) -> bool:
        """
        Check if the LLM service is accessible.

        Returns:
            True if service is healthy, False otherwise
        """
        try:
            response = self.client.chat.completions.create(
                model=self.chat_deployment,
                messages=[{"role": "user", "content": "Hi"}],
            )
            return bool(response.choices[0].message.content)
        except Exception as e:
            logger.error(f"LLM health check failed: {str(e)}")
            return False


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
