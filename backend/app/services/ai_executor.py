"""Executor layer for AI task actions.

Dispatches validated actions to TaskService for database operations.
This layer assumes all validation has already been performed by ai_validator.
"""

import uuid

from sqlmodel import Session

from app.schemas.ai import AIActionResponse, ActionType
from app.services.task_service import TaskService


def execute_action(
    action_response: AIActionResponse,
    session: Session,
    user_id: str,
) -> AIActionResponse:
    """Execute a validated AI action against the database.

    Args:
        action_response: The validated AI response to execute.
        session: Database session for operations.
        user_id: Authenticated user's ID.

    Returns:
        The AIActionResponse (unmodified). Database mutations
        are performed as side effects via TaskService.
    """
    action = action_response.action

    # Null action — no database operation needed
    if action.type is None:
        return action_response

    service = TaskService(session, user_id)
    payload = action.payload

    if action.type == ActionType.create:
        service.create_task(payload.title)

    elif action.type == ActionType.update:
        task_uuid = uuid.UUID(payload.task_id)
        if payload.title is not None:
            service.update_task(task_uuid, payload.title)

    elif action.type == ActionType.complete:
        task_uuid = uuid.UUID(payload.task_id)
        service.toggle_complete(task_uuid)

    return action_response
