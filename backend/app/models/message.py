"""Message model for persisting individual messages within conversations."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import Column, Float
from sqlalchemy.dialects.postgresql import ARRAY
from sqlmodel import Field, Relationship, SQLModel

try:
    from pgvector.sqlalchemy import Vector

    PGVECTOR_AVAILABLE = True
except ImportError:
    PGVECTOR_AVAILABLE = False

if TYPE_CHECKING:
    from app.models.conversation import Conversation


class Message(SQLModel, table=True):
    """A single message within a conversation.

    Each message has a role ("user" or "assistant") and text content.
    Messages are ordered chronologically within their conversation.
    User messages may have a vector embedding for semantic retrieval.
    """

    id: int | None = Field(default=None, primary_key=True)
    conversation_id: int = Field(foreign_key="conversation.id", index=True)
    role: str = Field()
    content: str = Field()
    created_at: datetime = Field(default_factory=datetime.utcnow)
    embedding: Any | None = Field(
        default=None,
        sa_column=Column(
            Vector(1536) if PGVECTOR_AVAILABLE else ARRAY(Float),
            nullable=True,
        ),
    )

    conversation: "Conversation" | None = Relationship(back_populates="messages")
