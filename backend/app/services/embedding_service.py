"""Embedding service for generating vector embeddings of user messages.

Uses the OpenAI Embeddings API to convert text into 1536-dimensional
float vectors for semantic similarity search. Falls back gracefully
to None on any API error — the pipeline continues with null embedding.
"""

import logging

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    RateLimitError,
)

from app.core.config import settings
from app.services.ai_service import client

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Generates vector embeddings via OpenAI Embeddings API.

    Reuses the existing AsyncOpenAI client from ai_service.py
    for connection pool sharing and consistent configuration.
    """

    async def generate_embedding(self, text: str) -> list[float] | None:
        """Generate a vector embedding for the given text.

        Args:
            text: The text to embed (typically a user message).

        Returns:
            A list of 1536 floats if successful, None on any failure.
        """
        try:
            response = await client.embeddings.create(
                model=settings.openai_embedding_model,
                input=text,
            )
            return response.data[0].embedding
        except APITimeoutError:
            logger.warning("Embedding generation timed out")
            return None
        except APIConnectionError:
            logger.warning("Embedding generation connection error")
            return None
        except RateLimitError:
            logger.warning("Embedding generation rate limited")
            return None
        except APIStatusError as e:
            logger.warning("Embedding generation API error: %s", e.status_code)
            return None
        except Exception:
            logger.warning("Embedding generation unexpected error", exc_info=True)
            return None


embedding_service = EmbeddingService()
