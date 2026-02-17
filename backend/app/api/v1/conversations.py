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
from app.schemas.memory_debug import MemoryDebugResponse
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
from app.services.embedding_service import embedding_service
from app.services.task_service import TaskService
from app.services.vector_repository import vector_repository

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
    user_message = conversation_service.add_message(
        conversation_id, "user", request.message
    )

    try:
        # Step 3: Generate embedding for user message (FR-001)
        embedding = await embedding_service.generate_embedding(request.message)

        # Step 4: Store embedding on message record (null if generation failed)
        conversation_service.update_message_embedding(user_message.id, embedding)

        # Step 5: Semantic similarity search (FR-011)
        semantic_results: list[dict] = []
        if embedding is not None:
            try:
                semantic_results = vector_repository.search_similar(
                    session=session,
                    conversation_id=conversation_id,
                    user_id=current_user,
                    query_embedding=embedding,
                    exclude_message_id=user_message.id,
                    top_k=settings.semantic_memory_top_k,
                )
            except Exception:
                semantic_results = []

        # Step 6: Fetch user tasks for context
        task_service = TaskService(session, current_user)
        user_tasks = task_service.list_tasks()

        # Step 6b: Build hybrid conversation context (semantic + recent window)
        context_messages = build_conversation_context(
            conversation_service=conversation_service,
            conversation_id=conversation_id,
            current_message=request.message,
            user_tasks=user_tasks,
            memory_window=settings.conversation_memory_window,
            semantic_messages=semantic_results,
        )

        # Step 7: Call AI service with conversation context
        ai_response = await interpret_message(
            message=request.message,
            user_tasks=user_tasks,
            messages=context_messages,
        )

        # Step 8: Validate AI response
        validated_response = validate_action(ai_response, session, current_user)

        # Step 9: Execute validated action
        result = execute_action(validated_response, session, current_user)

        # Step 10: Persist assistant message on success — no embedding (FR-003)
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


@router.get(
    "/{conversation_id}/memory/debug",
    response_model=MemoryDebugResponse,
)
async def debug_semantic_memory(
    conversation_id: int,
    q: str,
    current_user: CurrentUserId,
    session: Session = Depends(get_session),
):
    """Debug semantic memory retrieval for a given query.

    Returns the message IDs and similarity scores that would be retrieved
    for the given query text. Requires JWT authentication and conversation
    ownership (FR-026).
    """
    conversation_service = ConversationService(session, current_user)

    # Step 1: Validate conversation ownership (404/403)
    conversation_service.get_conversation(conversation_id)

    # Step 2: Generate embedding for query text
    query_embedding = await embedding_service.generate_embedding(q)

    # Step 3: If embedding generation failed, return empty results
    if query_embedding is None:
        return MemoryDebugResponse(
            conversation_id=conversation_id,
            query=q,
            retrieved_message_ids=[],
            similarity_scores=[],
        )

    # Step 4: Similarity search
    results = vector_repository.search_similar(
        session=session,
        conversation_id=conversation_id,
        user_id=current_user,
        query_embedding=query_embedding,
        exclude_message_id=0,
        top_k=settings.semantic_memory_top_k,
    )

    # Step 5: Return debug response
    return MemoryDebugResponse(
        conversation_id=conversation_id,
        query=q,
        retrieved_message_ids=[r["message_id"] for r in results],
        similarity_scores=[r["similarity"] for r in results],
    )
