"""AI context builder for assembling conversation history into prompts.

Constructs the OpenAI-compatible messages array from conversation history,
system prompt, and current user message. Does NOT call OpenAI — only builds
the context array.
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
) -> list[dict]:
    """Build the full OpenAI messages array with conversation context.

    Assembles:
    1. System prompt (with current task list injected)
    2. Recent conversation history (last N messages)
    3. Current user message

    Args:
        conversation_service: Service for fetching conversation messages.
        conversation_id: The conversation to build context for.
        current_message: The new user message being sent.
        user_tasks: The user's current task list for system prompt injection.
        memory_window: Maximum number of historical messages to include.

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
    for msg in recent_messages:
        messages.append({"role": msg.role, "content": msg.content})

    # 3. Current user message
    messages.append({"role": "user", "content": current_message})

    return messages
