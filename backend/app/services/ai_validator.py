"""Validation layer for AI-produced task actions.

Validates business rules that OpenAI Structured Outputs cannot enforce:
- Title length (1-255 characters)
- task_id existence in database
- task_id ownership by authenticated user
- type/payload null consistency
- Update has at least one change field
"""

import uuid

from fastapi import HTTPException, status
from sqlmodel import Session, select

from app.models.task import Task
from app.schemas.ai import AIActionResponse, ActionType


def validate_action(
    action_response: AIActionResponse,
    session: Session,
    user_id: str,
) -> AIActionResponse:
    """Validate an AI action response against business rules.

    Args:
        action_response: The parsed AI response to validate.
        session: Database session for ownership checks.
        user_id: Authenticated user's ID.

    Returns:
        The validated AIActionResponse (unmodified if valid).

    Raises:
        HTTPException: If validation fails (400, 403, or 404).
    """
    action = action_response.action

    # Check type/payload null consistency (FR-006)
    if (action.type is None) != (action.payload is None):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid action: type and payload must both be null or both be non-null.",
        )

    # If null action, no further validation needed
    if action.type is None:
        return action_response

    payload = action.payload

    # Validate based on action type
    if action.type == ActionType.create:
        _validate_create(payload)
    elif action.type == ActionType.update:
        _validate_update(payload, session, user_id)
    elif action.type == ActionType.complete:
        _validate_complete(payload, session, user_id)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported action type.",
        )

    return action_response


def _validate_create(payload) -> None:
    """Validate create action payload."""
    if not payload.title or len(payload.title.strip()) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Create action requires a non-empty title.",
        )
    if len(payload.title) > 255:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Task title must not exceed 255 characters.",
        )


def _validate_update(payload, session: Session, user_id: str) -> None:
    """Validate update action payload."""
    if not payload.task_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Update action requires a task_id.",
        )

    # At least one change field must be provided (FR-008)
    if payload.title is None and payload.description is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Update action requires at least one of title or description.",
        )

    # Validate title length if provided
    if payload.title is not None:
        if len(payload.title.strip()) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Task title must not be empty.",
            )
        if len(payload.title) > 255:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Task title must not exceed 255 characters.",
            )

    _verify_task_ownership(payload.task_id, session, user_id)


def _validate_complete(payload, session: Session, user_id: str) -> None:
    """Validate complete action payload."""
    if not payload.task_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Complete action requires a task_id.",
        )

    _verify_task_ownership(payload.task_id, session, user_id)


def _verify_task_ownership(
    task_id_str: str, session: Session, user_id: str
) -> Task:
    """Verify a task exists and belongs to the authenticated user.

    Args:
        task_id_str: Task ID string (UUID format).
        session: Database session.
        user_id: Authenticated user's ID.

    Returns:
        The verified Task object.

    Raises:
        HTTPException 400: If task_id is not a valid UUID.
        HTTPException 404: If task does not exist.
        HTTPException 403: If task belongs to another user.
    """
    # Parse UUID
    try:
        task_uuid = uuid.UUID(task_id_str)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid task_id format. Must be a valid UUID.",
        )

    # Check existence (query without user_id filter to distinguish 404 vs 403)
    statement = select(Task).where(Task.id == task_uuid)
    task = session.exec(statement).first()

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found.",
        )

    # Check ownership (FR-014, FR-015)
    if task.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to modify this task.",
        )

    return task
