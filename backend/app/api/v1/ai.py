"""AI action route handler.

Orchestrates the AI task action pipeline:
1. Authenticate via JWT
2. Validate message length
3. Call AI service (interpret_message)
4. Call validator (validate_action)
5. Call executor (execute_action)
6. Return response

This handler contains NO business logic — all logic resides in the
three service layers (FR-028).
"""

import openai
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

from app.auth.dependencies import CurrentUserId
from app.core.database import get_session
from app.schemas.ai import AIActionRequest, AIActionResponse
from app.services.ai_executor import execute_action
from app.services.ai_service import interpret_message
from app.services.ai_validator import validate_action
from app.services.task_service import TaskService

router = APIRouter(
    prefix="/ai",
    tags=["AI Actions"],
)


@router.post("/action", response_model=AIActionResponse)
async def ai_action(
    request: AIActionRequest,
    current_user: CurrentUserId,
    session: Session = Depends(get_session),
):
    """Process a natural language task action.

    Accepts a natural language message from an authenticated user.
    Uses AI to interpret intent and optionally execute a task
    operation (create, update, or complete). All actions are
    validated against the database before execution.
    """
    try:
        # Step 1: Fetch user's tasks for context injection
        service = TaskService(session, current_user)
        user_tasks = service.list_tasks()

        # Step 2: Call AI service to interpret the message
        ai_response = await interpret_message(request.message, user_tasks)

        # Step 3: Validate the AI's response against business rules
        validated_response = validate_action(ai_response, session, current_user)

        # Step 4: Execute the validated action
        result = execute_action(validated_response, session, current_user)

        return result

    except HTTPException:
        # Re-raise validation/auth errors as-is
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
