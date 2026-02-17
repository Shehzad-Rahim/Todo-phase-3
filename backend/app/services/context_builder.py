"""AI context builder for assembling conversation history into prompts.

Constructs the OpenAI-compatible messages array from conversation history,
system prompt, and current user message. Supports hybrid context combining
semantic retrieval with the recent sliding window. Does NOT call OpenAI —
only builds the context array.
"""

from app.models.message import Message
from app.models.task import Task
from app.services.ai_service import build_system_prompt
from app.services.conversation_service import ConversationService


def build_conversation_context(
    conversation_service: ConversationService,
    conversation_id: int,
    current_message: str,
    user_tasks: list[Task],
    memory_window: int,
    semantic_messages: list[dict] | None = None,
) -> list[dict]:
    """Build the full OpenAI messages array with hybrid conversation context.

    Assembles:
    1. System prompt (with current task list injected)
    2. Hybrid context: semantic retrieval results merged with recent window,
       deduplicated, sorted chronologically
    3. Current user message

    When semantic_messages is None or empty, behavior is identical to Phase 5
    (backward compatible — FR-032).

    Args:
        conversation_service: Service for fetching conversation messages.
        conversation_id: The conversation to build context for.
        current_message: The new user message being sent.
        user_tasks: The user's current task list for system prompt injection.
        memory_window: Maximum number of historical messages to include.
        semantic_messages: Optional results from VectorRepository.search_similar().
            Each dict has keys: message_id, content, role, created_at, similarity.

    Returns:
        List of message dicts in OpenAI Chat Completions format:
        [{"role": "system"|"user"|"assistant", "content": "..."}]
    """
    # 1. System prompt with current task context
    system_prompt = build_system_prompt(user_tasks)
    messages: list[dict] = [{"role": "system", "content": system_prompt}]

    # 2. Recent conversation history (chronological order)
    recent_messages: list[Message] = conversation_service.get_recent_messages(
        conversation_id, memory_window
    )

    # 3. Merge semantic results with recent messages (deduplicated)
    if semantic_messages:
        # Build set of IDs from recent messages for deduplication
        recent_ids = {msg.id for msg in recent_messages}

        # Collect all context entries: recent messages first
        merged: list[dict] = [
            {
                "id": msg.id,
                "role": msg.role,
                "content": msg.content,
                "created_at": msg.created_at,
            }
            for msg in recent_messages
        ]

        # Add semantic messages not already in recent window (FR-018)
        for sem_msg in semantic_messages:
            if sem_msg["message_id"] not in recent_ids:
                merged.append({
                    "id": sem_msg["message_id"],
                    "role": sem_msg["role"],
                    "content": sem_msg["content"],
                    "created_at": sem_msg["created_at"],
                })

        # Sort chronologically by created_at (FR-019)
        merged.sort(key=lambda x: x["created_at"])

        # Convert to OpenAI message format
        for entry in merged:
            messages.append({"role": entry["role"], "content": entry["content"]})
    else:
        # Phase 5 fallback: recent messages only (FR-032)
        for msg in recent_messages:
            messages.append({"role": msg.role, "content": msg.content})

    # 4. Current user message
    messages.append({"role": "user", "content": current_message})

    return messages
