"""Pydantic schemas for AI-powered task actions.

These models serve dual purpose:
1. OpenAI response_format: Constrains AI to produce this exact structure
2. API response body: Returned directly to the client

All optional fields use Optional[T] (nullable) for OpenAI Structured Outputs
compatibility, since strict mode requires all fields to be listed as required.
"""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ActionType(str, Enum):
    """Supported task action types."""

    create = "create"
    update = "update"
    complete = "complete"


class ActionPayload(BaseModel):
    """Action parameters for task operations.

    A union-style payload where required fields depend on the action type:
    - create: title required, task_id null
    - update: task_id required, at least one of title/description
    - complete: task_id required, title/description null
    """

    task_id: Optional[str] = Field(
        default=None,
        description="UUID of an existing task. Required for update and complete actions.",
    )
    title: Optional[str] = Field(
        default=None,
        description="Task title. Required for create, optional for update.",
    )
    description: Optional[str] = Field(
        default=None,
        description="Task description. Optional for create and update.",
    )


class Action(BaseModel):
    """Task action to execute.

    Invariant: type is null <-> payload is null.
    Both must be null together or both non-null.
    """

    type: Optional[ActionType] = Field(
        default=None,
        description="The task operation to perform. null indicates no action required.",
    )
    payload: Optional[ActionPayload] = Field(
        default=None,
        description="Action parameters. Must be null when type is null.",
    )


class AIActionResponse(BaseModel):
    """AI action response — used as both OpenAI response_format and API response.

    This model is passed to OpenAI's client.beta.chat.completions.parse()
    as the response_format parameter, constraining the AI output at the
    token generation level via Structured Outputs.
    """

    reply: str = Field(
        description="Natural language response to the user.",
    )
    action: Action = Field(
        description="Task action to execute (may be null-type for conversational responses).",
    )


class AIActionRequest(BaseModel):
    """Request body for the AI action endpoint."""

    message: str = Field(
        min_length=1,
        max_length=10000,
        description="Natural language message from the user.",
    )
