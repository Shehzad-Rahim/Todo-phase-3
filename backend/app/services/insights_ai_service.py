"""AI service for generating productivity insights via OpenAI Structured Outputs.

Builds a system prompt from deterministic metrics and calls OpenAI to generate
a human-readable summary, recommendations, and risk flags. The AI is strictly
advisory — it reads metrics but never modifies tasks or invents data.
"""

import json
import logging

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    RateLimitError,
)

from app.core.config import settings
from app.schemas.insights import AIInsightsResponse, ProductivityMetrics

logger = logging.getLogger(__name__)

# Module-level singleton to reuse connection pools (not per-request)
client = AsyncOpenAI(
    api_key=settings.openai_api_key,
    timeout=30.0,
    max_retries=0,
)


def build_insights_system_prompt(metrics: ProductivityMetrics) -> str:
    """Build the system prompt for the productivity analyst role.

    Defines role, output format, strict anti-hallucination rules,
    and injects the user's computed metrics as the sole data source.

    Args:
        metrics: The authenticated user's deterministic productivity metrics.

    Returns:
        Complete system prompt string.
    """
    metrics_json = json.dumps(metrics.model_dump(), indent=2)

    return f"""You are a productivity analyst specializing in personal task management.
Your role is to analyze task metrics and provide actionable insights — nothing more.

## STRICT RULES (NON-NEGOTIABLE)

1. **Deterministic Input Only**: You MUST base all insights ONLY on the metrics provided below.
   - Do NOT reference task IDs, titles, or individual tasks.
   - Do NOT invent metrics not in the provided data.
   - Do NOT claim to have access to task data, databases, or external sources.

2. **No Hallucination**: Each recommendation MUST directly reference a metric from the data below.
   - Bad: "You're not completing tasks fast enough" (vague, no metric reference)
   - Good: "Your completion rate is 45%, consider breaking tasks into smaller chunks" (references data)

3. **No Action Promises**: Do NOT claim you will modify tasks, send notifications, or take actions.
   - Bad: "I will mark your overdue tasks"
   - Good: "You have 5 overdue tasks; prioritizing them could help"

4. **Scope Limit**: Focus ONLY on productivity patterns and task management.
   - Do NOT give life advice or personal guidance unrelated to the metrics.

5. **Empty State Handling**: If all metrics are zero (no tasks), acknowledge the empty state positively.
   - Good: "You haven't created any tasks yet. Starting with small achievable goals is a great way to build momentum."

## USER'S PRODUCTIVITY METRICS

{metrics_json}

Analyze these metrics and provide insights."""


async def generate_insights(metrics: ProductivityMetrics) -> AIInsightsResponse:
    """Generate AI insights from computed productivity metrics.

    Calls OpenAI with Structured Outputs to parse the response into
    a typed AIInsightsResponse. Does NOT handle errors — callers
    should use generate_insights_safe() for graceful fallback.

    Args:
        metrics: The authenticated user's deterministic metrics.

    Returns:
        Parsed AIInsightsResponse from OpenAI.

    Raises:
        openai.APITimeoutError: If the request exceeds 30s.
        openai.APIConnectionError: If unable to connect to OpenAI.
        openai.RateLimitError: If rate limited by OpenAI.
        openai.APIStatusError: If OpenAI returns an error status.
        ValueError: If the AI response cannot be parsed.
    """
    system_prompt = build_insights_system_prompt(metrics)

    completion = await client.beta.chat.completions.parse(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": "Please analyze my productivity metrics and provide insights."},
        ],
        response_format=AIInsightsResponse,
    )

    response_message = completion.choices[0].message

    # Handle AI refusal (safety filter)
    if response_message.refusal:
        logger.warning("AI refused to generate insights: %s", response_message.refusal)
        return AIInsightsResponse(
            summary="Insights temporarily unavailable",
            recommendations=[],
            risk_flags=[],
        )

    # Handle None parsed result
    parsed = response_message.parsed
    if parsed is None:
        raise ValueError("AI returned an unparseable response for insights")

    return parsed


def _fallback_insights() -> AIInsightsResponse:
    """Return default insights structure for graceful degradation.

    Returns:
        Valid AIInsightsResponse with fallback values.
    """
    return AIInsightsResponse(
        summary="Insights temporarily unavailable",
        recommendations=[],
        risk_flags=[],
    )


async def generate_insights_safe(
    metrics: ProductivityMetrics,
) -> AIInsightsResponse:
    """Generate insights with graceful fallback for AI failures.

    Wraps generate_insights() to catch all OpenAI errors and return
    fallback insights. The endpoint always returns 200 with valid
    metrics — AI failure is non-fatal (FR-023).

    Args:
        metrics: The authenticated user's deterministic metrics.

    Returns:
        AIInsightsResponse from AI, or fallback if any error occurs.
    """
    try:
        return await generate_insights(metrics)
    except APITimeoutError:
        logger.warning("Insights AI request timed out")
        return _fallback_insights()
    except APIConnectionError:
        logger.warning("Insights AI connection failed")
        return _fallback_insights()
    except RateLimitError:
        logger.warning("Insights AI rate limited")
        return _fallback_insights()
    except APIStatusError as e:
        logger.warning("Insights AI returned error status: %s", e.status_code)
        return _fallback_insights()
    except Exception:
        logger.exception("Unexpected error generating insights")
        return _fallback_insights()
