"""Message model for persisting individual messages within conversations."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.conversation import Conversation


class Message(SQLModel, table=True):
    """A single message within a conversation.

    Each message has a role ("user" or "assistant") and text content.
    Messages are ordered chronologically within their conversation.
    """

    id: int | None = Field(default=None, primary_key=True)
    conversation_id: int = Field(foreign_key="conversation.id", index=True)
    role: str = Field()
    content: str = Field()
    created_at: datetime = Field(default_factory=datetime.utcnow)

    conversation: "Conversation" | None = Relationship(back_populates="messages")
