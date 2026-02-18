"""Productivity Insights REST API endpoint.

Provides GET /api/v1/insights returning deterministic metrics
and AI-generated insights for the authenticated user.
"""

from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.auth.dependencies import CurrentUserId
from app.core.database import get_session
from app.schemas.insights import ProductivityInsightsResponse
from app.services.insights_ai_service import generate_insights_safe
from app.services.insights_service import InsightsService

router = APIRouter(
    prefix="/insights",
    tags=["insights"],
)


@router.get("", response_model=ProductivityInsightsResponse)
async def get_insights(
    current_user: CurrentUserId,
    session: Session = Depends(get_session),
) -> ProductivityInsightsResponse:
    """Get productivity insights for the authenticated user.

    Computes deterministic metrics from the user's task history,
    then sends them to OpenAI for AI-generated insights.

    Returns:
        ProductivityInsightsResponse with metrics and AI insights.
    """
    service = InsightsService(session, current_user)
    metrics = service.compute_metrics()

    insights = await generate_insights_safe(metrics)

    return ProductivityInsightsResponse(
        metrics=metrics,
        insights=insights,
    )
