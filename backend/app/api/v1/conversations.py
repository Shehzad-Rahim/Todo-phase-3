"""Conversation route handlers.

Orchestrates the conversation pipeline:
- Create conversations
- Send messages with AI context
- Retrieve conversation history

Route handlers contain NO business logic — all logic resides in
the service layers (FR-025).
"""

import openai
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

from app.auth.dependencies import CurrentUserId
from app.core.config import settings
from app.core.database import get_session
from app.schemas.ai import AIActionResponse
from app.schemas.conversation import (
    CreateConversationResponse,
    GetConversationResponse,
    MessageResponse,
    SendMessageRequest,
)
from app.services.ai_executor import execute_action
from app.services.ai_service import interpret_message
from app.services.ai_validator import validate_action
from app.services.context_builder import build_conversation_context
from app.services.conversation_service import ConversationService
from app.services.task_service import TaskService

router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"],
)


@router.post("", response_model=CreateConversationResponse, status_code=201)
def create_conversation(
    current_user: CurrentUserId,
    session: Session = Depends(get_session),
):
    """Create a new conversation for the authenticated user.

    Returns the conversation ID for subsequent message operations.
    """
    service = ConversationService(session, current_user)
    conversation = service.create_conversation()
    return CreateConversationResponse(conversation_id=conversation.id)


@router.post(
    "/{conversation_id}/messages",
    response_model=AIActionResponse,
)
async def send_message(
    conversation_id: int,
    request: SendMessageRequest,
    current_user: CurrentUserId,
    session: Session = Depends(get_session),
):
    """Send a message in a conversation and receive an AI response.

    Orchestrates the full pipeline:
    1. Validate conversation ownership
    2. Persist user message (before AI call)
    3. Build AI context from conversation history + user tasks
    4. Call AI service with conversation context
    5. Validate AI response
    6. Execute validated action
    7. Persist assistant message (after success only)
    8. Return structured response
    """
    conversation_service = ConversationService(session, current_user)

    # Step 1: Validate conversation ownership (404/403)
    conversation_service.get_conversation(conversation_id)

    # Step 2: Persist user message BEFORE AI call (FR-005)
    conversation_service.add_message(conversation_id, "user", request.message)

    try:
        # Step 3: Fetch user tasks for context
        task_service = TaskService(session, current_user)
        user_tasks = task_service.list_tasks()

        # Step 4: Build conversation context
        context_messages = build_conversation_context(
            conversation_service=conversation_service,
            conversation_id=conversation_id,
            current_message=request.message,
            user_tasks=user_tasks,
            memory_window=settings.conversation_memory_window,
        )

        # Step 5: Call AI service with conversation context
        ai_response = await interpret_message(
            message=request.message,
            user_tasks=user_tasks,
            messages=context_messages,
        )

        # Step 6: Validate AI response
        validated_response = validate_action(ai_response, session, current_user)

        # Step 7: Execute validated action
        result = execute_action(validated_response, session, current_user)

        # Step 8: Persist assistant message on success (FR-006)
        conversation_service.add_message(
            conversation_id, "assistant", result.reply
        )

        return result

    except HTTPException:
        raise

    except openai.APITimeoutError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI service timed out. Please try again.",
        )

    except openai.APIConnectionError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI service is currently unavailable.",
        )

    except openai.RateLimitError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI service is currently overloaded. Please try again later.",
        )

    except openai.APIStatusError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI service encountered an error. Please try again.",
        )

    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to process your request. Please try again.",
        )

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to process your request. Please try again.",
        )


@router.get("/{conversation_id}", response_model=GetConversationResponse)
def get_conversation(
    conversation_id: int,
    current_user: CurrentUserId,
    session: Session = Depends(get_session),
):
    """Retrieve a conversation with full message history.

    Returns all messages in chronological order. Only the
    conversation owner can access it.
    """
    conversation_service = ConversationService(session, current_user)

    # Validate conversation ownership (404/403)
    conversation_service.get_conversation(conversation_id)

    # Fetch all messages in chronological order
    messages = conversation_service.get_all_messages(conversation_id)

    return GetConversationResponse(
        conversation_id=conversation_id,
        messages=[
            MessageResponse(
                role=msg.role,
                content=msg.content,
                created_at=msg.created_at,
            )
            for msg in messages
        ],
    )
