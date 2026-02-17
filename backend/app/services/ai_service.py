"""AI service for natural language task interpretation.

Handles system prompt construction and OpenAI API communication.
Uses OpenAI Structured Outputs to enforce response schema at the token level.
"""

from openai import AsyncOpenAI

from app.core.config import settings
from app.models.task import Task
from app.schemas.ai import AIActionResponse

# Module-level singleton to reuse connection pools (not per-request)
client = AsyncOpenAI(
    api_key=settings.openai_api_key,
    timeout=30.0,
    max_retries=0,
)


def build_system_prompt(tasks: list[Task]) -> str:
    """Build the system prompt with task context injection.

    Defines the assistant role, action rules, and injects the user's
    current tasks so the AI can reference real task IDs.

    Args:
        tasks: The authenticated user's current task list.

    Returns:
        Complete system prompt string.
    """
    task_list = ""
    if tasks:
        task_lines = []
        for t in tasks:
            status = "completed" if t.is_completed else "pending"
            task_lines.append(f"- ID: {t.id} | Title: {t.title} | Status: {status}")
        task_list = "\n".join(task_lines)
    else:
        task_list = "(No tasks yet)"

    return f"""You are a task management assistant. You help users create, update, and complete tasks.

You MUST respond using the structured JSON format. Your response will be parsed as a structured object.

## Action Rules

1. **create**: Use when the user wants to create a new task. Set action.type to "create" and provide a title in action.payload.title. Do NOT set task_id for create actions.
2. **update**: Use when the user wants to rename or modify an existing task. Set action.type to "update", provide the task_id in action.payload.task_id, and at least one of title or description in the payload.
3. **complete**: Use when the user wants to mark a task as done/complete. Set action.type to "complete" and provide the task_id in action.payload.task_id.
4. **null action**: When the user is just chatting, asking questions, or the request is ambiguous, set action.type to null and action.payload to null. Provide a helpful reply.

## Important Rules

- You MUST ONLY reference task IDs from the user's task list below. NEVER invent or guess task IDs.
- If the user refers to a task by title or description, match it to a task from the list below using its ID.
- If the user's intent is ambiguous or unclear, ask for clarification rather than guessing. Set action.type to null.
- If the user asks to create a task but provides no identifiable title, ask for clarification. Set action.type to null.
- Always provide a friendly, helpful reply explaining what you did or what you need.

## User's Current Tasks

{task_list}"""


async def interpret_message(
    message: str,
    user_tasks: list[Task],
    messages: list[dict] | None = None,
) -> AIActionResponse:
    """Interpret a user's natural language message using OpenAI.

    Calls OpenAI with Structured Outputs to parse the user's intent
    into a typed AIActionResponse.

    Args:
        message: The user's natural language message.
        user_tasks: The user's current task list for context injection.
        messages: Optional pre-built messages array for conversation context.
            When provided, used directly instead of constructing a single-turn
            [system, user] pair. When None, behavior is identical to Phase 4.

    Returns:
        Parsed AIActionResponse from OpenAI.

    Raises:
        openai.APITimeoutError: If the request exceeds 30s.
        openai.APIConnectionError: If unable to connect to OpenAI.
        openai.RateLimitError: If rate limited by OpenAI.
        openai.APIStatusError: If OpenAI returns an error status.
        ValueError: If the AI response cannot be parsed.
    """
    if messages is None:
        system_prompt = build_system_prompt(user_tasks)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": message},
        ]

    completion = await client.beta.chat.completions.parse(
        model=settings.openai_model,
        messages=messages,
        response_format=AIActionResponse,
    )

    response_message = completion.choices[0].message

    # Handle AI refusal (safety filter)
    if response_message.refusal:
        return AIActionResponse(
            reply="I'm sorry, I can't help with that request. Please ask me about task management.",
            action={"type": None, "payload": None},
        )

    # Handle None parsed result
    parsed = response_message.parsed
    if parsed is None:
        raise ValueError("AI returned an unparseable response")

    return parsed
