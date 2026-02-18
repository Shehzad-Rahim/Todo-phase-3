# Quickstart: AI Productivity Insights Engine

**Feature**: 007-productivity-insights | **Date**: 2026-02-17

## Prerequisites

- Backend running on `http://localhost:8000`
- Valid JWT token (from Better Auth frontend login)
- OpenAI API key configured in `.env`
- At least one task created via the Task CRUD API

## Environment Variables (New)

Add to `backend/.env`:

```bash
# Optional — defaults shown
INSIGHTS_OVERDUE_THRESHOLD_DAYS=7
INSIGHTS_TREND_WINDOW_DAYS=30
```

No new dependencies required beyond existing `openai>=1.40.0`.

## Quick Test

### 1. Get Insights

```bash
curl -s http://localhost:8000/api/v1/insights \
  -H "Authorization: Bearer <YOUR_JWT_TOKEN>" | jq
```

### 2. Expected Response (with tasks)

```json
{
  "metrics": {
    "total_tasks": 20,
    "completed_tasks": 12,
    "pending_tasks": 8,
    "overdue_tasks": 3,
    "completion_rate": 60.0,
    "average_completion_time_days": 2.5,
    "tasks_per_day": 0.67,
    "most_active_weekday": "Monday"
  },
  "insights": {
    "summary": "You have a solid 60% completion rate...",
    "recommendations": [
      "Review your 3 overdue tasks..."
    ],
    "risk_flags": [
      "Growing backlog risk: 3 overdue tasks..."
    ]
  }
}
```

### 3. Expected Response (zero tasks)

```json
{
  "metrics": {
    "total_tasks": 0,
    "completed_tasks": 0,
    "pending_tasks": 0,
    "overdue_tasks": 0,
    "completion_rate": 0.0,
    "average_completion_time_days": 0.0,
    "tasks_per_day": 0.0,
    "most_active_weekday": "None"
  },
  "insights": {
    "summary": "You haven't created any tasks yet...",
    "recommendations": ["Create your first task..."],
    "risk_flags": []
  }
}
```

### 4. Expected Response (AI unavailable)

Metrics are always returned. Insights fall back gracefully:

```json
{
  "metrics": { "...": "always computed" },
  "insights": {
    "summary": "Insights temporarily unavailable",
    "recommendations": [],
    "risk_flags": []
  }
}
```

### 5. Unauthenticated Request

```bash
curl -s http://localhost:8000/api/v1/insights | jq
# → { "detail": "Not authenticated" } (401)
```

## New Files Overview

| File | Purpose |
|------|---------|
| `backend/app/schemas/insights.py` | Pydantic models: `ProductivityMetrics`, `AIInsightsResponse`, `ProductivityInsightsResponse` |
| `backend/app/services/insights_service.py` | Analytics computation (8 metrics) from Task data |
| `backend/app/services/insights_ai_service.py` | AI prompt builder + OpenAI call with fallback |
| `backend/app/api/v1/insights.py` | `GET /api/v1/insights` endpoint |

## Modified Files

| File | Change |
|------|--------|
| `backend/app/core/config.py` | Add `insights_overdue_threshold_days`, `insights_trend_window_days` |
| `backend/.env.example` | Document new env vars |
| `backend/app/main.py` | Register insights router |

## Architecture

```
GET /api/v1/insights (JWT required)
    ↓
insights.py (router)
    ↓
insights_service.py → ProductivityMetrics (deterministic, from DB)
    ↓
insights_ai_service.py → AIInsights (AI-generated, with fallback)
    ↓
ProductivityInsightsResponse { metrics, insights }
```
