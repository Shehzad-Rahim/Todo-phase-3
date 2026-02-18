"""Pydantic schemas for the Productivity Insights Engine.

These models serve dual purpose:
1. ProductivityMetrics: Deterministic analytics computed from Task data
2. AIInsightsResponse: OpenAI response_format for Structured Outputs
3. ProductivityInsightsResponse: Full endpoint response combining both

All fields are required (non-optional) to guarantee complete responses.
"""

from pydantic import BaseModel, Field


class ProductivityMetrics(BaseModel):
    """Deterministic productivity metrics computed from the user's task history.

    All 8 fields are computed fresh on every request via Python-side
    aggregation over the user's tasks. No AI involvement.
    """

    total_tasks: int = Field(
        description="Total task count for the authenticated user.",
    )
    completed_tasks: int = Field(
        description="Tasks where is_completed is true.",
    )
    pending_tasks: int = Field(
        description="Tasks where is_completed is false.",
    )
    overdue_tasks: int = Field(
        description="Pending tasks older than the overdue threshold.",
    )
    completion_rate: float = Field(
        description="Percentage of tasks completed: (completed / total) * 100, or 0.0.",
    )
    average_completion_time_days: float = Field(
        description="Mean elapsed days between created_at and updated_at for completed tasks.",
    )
    tasks_per_day: float = Field(
        description="Average daily task creation count within the trend window.",
    )
    most_active_weekday: str = Field(
        description="Weekday name with the most task creations, or 'None'.",
    )


class AIInsightsResponse(BaseModel):
    """AI-generated productivity insights — used as OpenAI response_format.

    This model is passed to client.beta.chat.completions.parse()
    as the response_format parameter, constraining AI output at the
    token generation level via Structured Outputs.
    """

    summary: str = Field(
        description="Human-readable productivity summary.",
    )
    recommendations: list[str] = Field(
        description="Actionable suggestions based on the user's metrics.",
    )
    risk_flags: list[str] = Field(
        description="Identified risk patterns based on the user's metrics.",
    )


class ProductivityInsightsResponse(BaseModel):
    """Full endpoint response combining deterministic metrics and AI insights."""

    metrics: ProductivityMetrics = Field(
        description="Deterministic productivity metrics computed from the user's tasks.",
    )
    insights: AIInsightsResponse = Field(
        description="AI-generated insights, or fallback if AI is unavailable.",
    )
