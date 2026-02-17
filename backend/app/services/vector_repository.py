"""Vector repository for semantic similarity search against message embeddings.

Supports two backends:
1. pgvector: Uses the <=> cosine distance operator via raw SQL (preferred)
2. Fallback: Loads embeddings into Python and computes cosine similarity with math module

All queries enforce user isolation via JOIN to conversation table with user_id filter.
"""

import logging
import math

from sqlalchemy import text
from sqlmodel import Session

from app.models.message import PGVECTOR_AVAILABLE

logger = logging.getLogger(__name__)


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two vectors using pure Python."""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class VectorRepository:
    """Performs similarity search against stored message embeddings.

    User isolation: All queries JOIN conversation table and filter by user_id,
    ensuring no cross-user embedding access is possible (FR-027, FR-028).
    """

    def search_similar(
        self,
        session: Session,
        conversation_id: int,
        user_id: str,
        query_embedding: list[float],
        exclude_message_id: int,
        top_k: int,
    ) -> list[dict]:
        """Find the top-K most similar past user messages by cosine similarity.

        Args:
            session: Database session.
            conversation_id: The conversation to search within.
            user_id: The authenticated user's ID (for isolation).
            query_embedding: The embedding vector to search against.
            exclude_message_id: Message ID to exclude (typically the current message).
            top_k: Maximum number of results to return.

        Returns:
            List of dicts with keys: message_id, content, role, created_at, similarity.
            Returns empty list on any error.
        """
        try:
            if PGVECTOR_AVAILABLE:
                return self._search_pgvector(
                    session, conversation_id, user_id,
                    query_embedding, exclude_message_id, top_k,
                )
            else:
                return self._search_fallback(
                    session, conversation_id, user_id,
                    query_embedding, exclude_message_id, top_k,
                )
        except Exception:
            logger.warning("Similarity search failed", exc_info=True)
            return []

    def _search_pgvector(
        self,
        session: Session,
        conversation_id: int,
        user_id: str,
        query_embedding: list[float],
        exclude_message_id: int,
        top_k: int,
    ) -> list[dict]:
        """Similarity search using pgvector <=> cosine distance operator."""
        sql = text("""
            SELECT m.id, m.content, m.role, m.created_at,
                1 - (m.embedding <=> :query_embedding::vector) AS similarity
            FROM message m
            JOIN conversation c ON m.conversation_id = c.id
            WHERE m.conversation_id = :conversation_id
              AND c.user_id = :user_id
              AND m.role = 'user'
              AND m.embedding IS NOT NULL
              AND m.id != :exclude_message_id
            ORDER BY m.embedding <=> :query_embedding::vector
            LIMIT :top_k
        """)

        result = session.execute(
            sql,
            {
                "query_embedding": str(query_embedding),
                "conversation_id": conversation_id,
                "user_id": user_id,
                "exclude_message_id": exclude_message_id,
                "top_k": top_k,
            },
        )

        return [
            {
                "message_id": row.id,
                "content": row.content,
                "role": row.role,
                "created_at": row.created_at,
                "similarity": float(row.similarity),
            }
            for row in result
        ]

    def _search_fallback(
        self,
        session: Session,
        conversation_id: int,
        user_id: str,
        query_embedding: list[float],
        exclude_message_id: int,
        top_k: int,
    ) -> list[dict]:
        """Fallback similarity search using Python-side cosine computation."""
        # User isolation: JOIN conversation to filter by user_id (FR-027)
        sql = text("""
            SELECT m.id, m.content, m.role, m.created_at, m.embedding
            FROM message m
            JOIN conversation c ON m.conversation_id = c.id
            WHERE m.conversation_id = :conversation_id
              AND c.user_id = :user_id
              AND m.role = 'user'
              AND m.embedding IS NOT NULL
              AND m.id != :exclude_message_id
        """)

        result = session.execute(
            sql,
            {
                "conversation_id": conversation_id,
                "user_id": user_id,
                "exclude_message_id": exclude_message_id,
            },
        )

        scored = []
        for row in result:
            stored_embedding = list(row.embedding)
            similarity = _cosine_similarity(query_embedding, stored_embedding)
            scored.append({
                "message_id": row.id,
                "content": row.content,
                "role": row.role,
                "created_at": row.created_at,
                "similarity": similarity,
            })

        scored.sort(key=lambda x: x["similarity"], reverse=True)
        return scored[:top_k]


vector_repository = VectorRepository()
