# Implementation Plan: AI Productivity Insights Engine

**Branch**: `007-productivity-insights` | **Date**: 2026-02-17 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/007-productivity-insights/spec.md`

## Summary

Add a `GET /api/v1/insights` endpoint that computes 8 deterministic productivity metrics from the user's Task history (via Python-side aggregation over a single indexed query) and generates AI-powered insights (summary, recommendations, risk flags) using OpenAI Structured Outputs. AI failures fall back gracefully — metrics always return. No Task model schema changes.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI, SQLModel, openai>=1.40.0, pydantic, pyjwt
**Storage**: Neon PostgreSQL (existing Task table, no schema changes)
**Testing**: Manual API testing (curl), `ast.parse` syntax validation
**Target Platform**: Linux server (Docker/WSL2)
**Project Type**: Web application (backend only for this spec)
**Performance Goals**: < 3 seconds p95 (including AI call latency)
**Constraints**: Single indexed query per request, Python-side aggregation
**Scale/Scope**: Per-user analytics, < 10K tasks per user expected

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Layered Architecture | PASS | New service layer (insights_service, insights_ai_service) → API router. No layer bypass. |
| II. Stateless Server | PASS | Metrics computed fresh per request. No caching. No in-memory state. |
| III. Authentication Model | PASS | JWT required via `CurrentUserId` dependency. Same pattern as tasks/ai/conversations. |
| VII. Spec Separation | PASS | Single architectural boundary — analytics computation + insights endpoint. |
| VIII. Database Integrity | PASS | No new models. Uses existing Task model with `user_id` ownership. |
| IX. Error Handling | PASS | Structured JSON errors. AI failure → 200 with fallback. DB failure → 500 with `detail`. |
| XII. Prohibited Practices | PASS | No in-memory state. No hardcoded user IDs. No direct DB from AI. |
| XIV. Determinism | PASS | 8 metrics are deterministic. AI output is advisory only (FR-009, FR-016). |
| XV. Deliverable Structure | PASS | All new files under `backend/`. Spec under `specs/007-*/`. |

## Project Structure

### Documentation (this feature)

```text
specs/007-productivity-insights/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   └── insights.yaml    # Phase 1 output (OpenAPI contract)
└── tasks.md             # Phase 2 output (/sp.tasks command)
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── api/v1/
│   │   └── insights.py          # NEW — GET /api/v1/insights endpoint
│   ├── schemas/
│   │   └── insights.py          # NEW — Pydantic models (metrics + AI insights)
│   ├── services/
│   │   ├── insights_service.py  # NEW — Deterministic analytics computation
│   │   └── insights_ai_service.py  # NEW — AI prompt + OpenAI call + fallback
│   ├── core/
│   │   └── config.py            # MODIFIED — Add 2 config settings
│   └── main.py                  # MODIFIED — Register insights router
├── .env.example                 # MODIFIED — Document new env vars
```

**Structure Decision**: Web application (backend only). 4 new files, 3 modified files. All under existing `backend/` directory structure. Follows established patterns from Phase 2 (TaskService), Phase 4 (ai_service/Structured Outputs), and Phase 5 (context_builder).

## Technical Design

### Request Flow

```
Client → GET /api/v1/insights (Authorization: Bearer <JWT>)
    ↓
[1] insights.py: Extract user_id from JWT via CurrentUserId
    ↓
[2] insights.py: Get DB session via get_session dependency
    ↓
[3] insights_service.py: Fetch all user tasks (single query, user_id indexed)
    ↓
[4] insights_service.py: Compute 8 deterministic metrics in Python
    → ProductivityMetrics object
    ↓
[5] insights_ai_service.py: Build system prompt from metrics
    ↓
[6] insights_ai_service.py: Call OpenAI Structured Outputs
    → Parse AIInsightsResponse
    ↓
[7] insights_ai_service.py: On AI failure → return fallback insights
    ↓
[8] insights.py: Return { metrics: ProductivityMetrics, insights: AIInsights }
```

### Key Design Decisions

**D1: Python-side aggregation (not SQL aggregation)**
- *Why*: Single query + Python computation avoids 4+ round-trips. Task sets are small (< 10K per user). Simpler to test and maintain.
- *Alternative rejected*: SQL `func.count()`, `func.avg()`, `extract('dow', ...)` — more complex, not needed at this scale.

**D2: Separate service files (not extending ai_service.py)**
- *Why*: Phase 4's ai_service.py is tightly coupled to task management (build_system_prompt takes tasks, returns AIActionResponse). Insights has different input (metrics), output (AIInsightsResponse), and prompt structure.
- *Files*: `insights_service.py` (computation) + `insights_ai_service.py` (AI call)

**D3: Own AsyncOpenAI singleton (not importing from ai_service)**
- *Why*: Decouples Phase 7 from Phase 4. Each module owns its client with identical configuration. No import dependency between feature boundaries.

**D4: Overdue = pending tasks older than configurable threshold**
- *Why*: Task model has no `due_date` field. Age from `created_at` is the best proxy. Default 7 days, configurable via `INSIGHTS_OVERDUE_THRESHOLD_DAYS`.

**D5: Average completion time = `updated_at - created_at` for completed tasks**
- *Why*: `updated_at` is set when `toggle_complete()` is called (task_service.py line 84). No explicit "completed_at" exists. This is the closest proxy.

### Pydantic Schema Design

```python
# backend/app/schemas/insights.py

class ProductivityMetrics(BaseModel):
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    overdue_tasks: int
    completion_rate: float
    average_completion_time_days: float
    tasks_per_day: float
    most_active_weekday: str

class AIInsightsResponse(BaseModel):
    """Used as OpenAI response_format for Structured Outputs."""
    summary: str
    recommendations: list[str]
    risk_flags: list[str]

class ProductivityInsightsResponse(BaseModel):
    """Full endpoint response combining metrics + AI insights."""
    metrics: ProductivityMetrics
    insights: AIInsightsResponse
```

### Error Handling Strategy

| Scenario | HTTP Status | Response |
|----------|-------------|----------|
| Success (AI + metrics) | 200 | `{ metrics: {...}, insights: {...} }` |
| AI failure (any kind) | 200 | `{ metrics: {...}, insights: { summary: "Insights temporarily unavailable", ... } }` |
| Missing/invalid JWT | 401 | `{ detail: "Not authenticated" }` |
| Database failure | 500 | `{ detail: "Internal server error" }` |

### Configuration

| Setting | Env Var | Default | Type |
|---------|---------|---------|------|
| `insights_overdue_threshold_days` | `INSIGHTS_OVERDUE_THRESHOLD_DAYS` | `7` | `int` |
| `insights_trend_window_days` | `INSIGHTS_TREND_WINDOW_DAYS` | `30` | `int` |

## Complexity Tracking

No constitution violations. All 15 principles pass. No complexity justifications needed.
