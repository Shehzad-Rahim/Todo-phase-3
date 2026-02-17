"""Pydantic schemas for conversation API endpoints."""

from datetime import datetime

from pydantic import BaseModel, Field


class SendMessageRequest(BaseModel):
    """Request body for sending a message in a conversation."""

    message: str = Field(min_length=1, max_length=10000)


class CreateConversationResponse(BaseModel):
    """Response body for creating a new conversation."""

    conversation_id: int


class MessageResponse(BaseModel):
    """A single message in a conversation response."""

    role: str
    content: str
    created_at: datetime


class GetConversationResponse(BaseModel):
    """Response body for retrieving a conversation with message history."""

    conversation_id: int
    messages: list[MessageResponse]
