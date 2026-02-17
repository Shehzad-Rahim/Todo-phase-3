"""Conversation repository layer for all conversation DB operations.

Handles conversation creation, ownership verification, message persistence,
and message retrieval. All queries are scoped by authenticated user ID.
"""

from fastapi import HTTPException, status
from sqlmodel import Session, select

from app.models.conversation import Conversation
from app.models.message import Message


class ConversationService:
    """Service class for conversation and message operations.

    All operations are scoped to a specific user to enforce isolation.
    Follows the same pattern as TaskService.
    """

    def __init__(self, session: Session, user_id: str):
        self.session = session
        self.user_id = user_id

    def create_conversation(self) -> Conversation:
        """Create a new conversation for the authenticated user.

        Returns:
            Newly created Conversation object with assigned ID.
        """
        conversation = Conversation(user_id=self.user_id)
        self.session.add(conversation)
        self.session.commit()
        self.session.refresh(conversation)
        return conversation

    def get_conversation(self, conversation_id: int) -> Conversation:
        """Get a conversation by ID with ownership verification.

        Uses two-step verification: first checks existence (404),
        then checks ownership (403).

        Args:
            conversation_id: The conversation's integer ID.

        Returns:
            Conversation object if found and owned by user.

        Raises:
            HTTPException: 404 if conversation not found, 403 if not owned.
        """
        conversation = self.session.get(Conversation, conversation_id)

        if conversation is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found.",
            )

        if conversation.user_id != self.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this conversation.",
            )

        return conversation

    def add_message(self, conversation_id: int, role: str, content: str) -> Message:
        """Create and persist a message in a conversation.

        Args:
            conversation_id: The parent conversation's ID.
            role: Message role ("user" or "assistant").
            content: Message text content.

        Returns:
            Newly created Message object.
        """
        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
        )
        self.session.add(message)
        self.session.commit()
        self.session.refresh(message)
        return message

    def get_recent_messages(self, conversation_id: int, limit: int) -> list[Message]:
        """Fetch the most recent N messages for context building.

        Returns messages in chronological order (ascending created_at)
        for correct conversation flow in AI context.

        Args:
            conversation_id: The conversation's ID.
            limit: Maximum number of messages to retrieve.

        Returns:
            List of Message objects in chronological order.
        """
        # Subquery to get the most recent N messages by descending order,
        # then re-order ascending for chronological context
        statement = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        recent_desc = list(self.session.exec(statement).all())
        # Reverse to chronological order
        return list(reversed(recent_desc))

    def update_message_embedding(
        self, message_id: int, embedding: list[float] | None
    ) -> None:
        """Store a vector embedding on a message record.

        Args:
            message_id: The message's integer ID.
            embedding: The embedding vector (1536 floats) or None if generation failed.
        """
        message = self.session.get(Message, message_id)
        if message is not None:
            message.embedding = embedding
            self.session.commit()
            self.session.refresh(message)

    def get_all_messages(self, conversation_id: int) -> list[Message]:
        """Fetch all messages for a conversation in chronological order.

        Args:
            conversation_id: The conversation's ID.

        Returns:
            List of all Message objects in chronological order.
        """
        statement = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc())
        )
        return list(self.session.exec(statement).all())
