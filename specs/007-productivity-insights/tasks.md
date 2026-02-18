# Tasks: AI Productivity Insights Engine

**Input**: Design documents from `/specs/007-productivity-insights/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/insights.yaml

**Tests**: Not explicitly requested in feature specification — test tasks omitted.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration settings and environment variable documentation for the insights feature.

- [x] T001 Add `insights_overdue_threshold_days` (int, default 7) and `insights_trend_window_days` (int, default 30) settings to the Settings class in `backend/app/core/config.py`
- [x] T002 [P] Add `INSIGHTS_OVERDUE_THRESHOLD_DAYS` and `INSIGHTS_TREND_WINDOW_DAYS` entries to `backend/.env.example` with default values and comments

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Pydantic schemas shared across all user stories. MUST be complete before any user story can begin.

**CRITICAL**: No user story work can begin until this phase is complete.

- [x] T003 Create `backend/app/schemas/insights.py` with three Pydantic models: `ProductivityMetrics` (8 fields: total_tasks, completed_tasks, pending_tasks, overdue_tasks, completion_rate, average_completion_time_days, tasks_per_day, most_active_weekday), `AIInsightsResponse` (3 fields: summary, recommendations, risk_flags — used as OpenAI response_format), and `ProductivityInsightsResponse` (2 fields: metrics, insights — full endpoint response). All fields required (non-optional). Follow patterns from `backend/app/schemas/ai.py`.

**Checkpoint**: Schemas ready — user story implementation can now begin.

---

## Phase 3: User Story 1 — View Deterministic Task Metrics (Priority: P1) MVP

**Goal**: Compute 8 deterministic productivity metrics from the user's task history and return them in a structured response. Delivers standalone value without AI.

**Independent Test**: Call `GET /api/v1/insights` with a valid JWT. Verify the `metrics` object contains all 8 computed fields with correct values.

### Implementation for User Story 1

- [x] T004 [US1] Create `backend/app/services/insights_service.py` with class `InsightsService(session, user_id)` following the TaskService pattern. Implement `compute_metrics() -> ProductivityMetrics` that: (1) fetches all user tasks via single query `select(Task).where(Task.user_id == self.user_id)`, (2) computes `total_tasks` = len(tasks), `completed_tasks` = count where is_completed, `pending_tasks` = total - completed, (3) computes `overdue_tasks` = count pending tasks where `(now - created_at).days > settings.insights_overdue_threshold_days`, (4) computes `completion_rate` = (completed/total)*100 or 0.0, (5) computes `average_completion_time_days` = mean of `(updated_at - created_at).total_seconds() / 86400` for completed tasks or 0.0, (6) computes `tasks_per_day` = count of tasks created within trend window / window days or 0.0, (7) computes `most_active_weekday` using `collections.Counter` on `created_at.weekday()` mapped to day names or "None". Import settings from `app.core.config`. All computations are Python-side (FR-009). All queries filtered by user_id (FR-010).
- [x] T005 [US1] Create `backend/app/api/v1/insights.py` with router (prefix="/insights", tags=["insights"]). Add `GET ""` endpoint with dependencies `current_user: CurrentUserId` and `session: Session = Depends(get_session)`. Instantiate `InsightsService(session, current_user)`, call `compute_metrics()`, return `ProductivityInsightsResponse(metrics=metrics, insights=AIInsightsResponse(summary="Insights temporarily unavailable", recommendations=[], risk_flags=[]))`. This is a stub — AI integration comes in US2. Import patterns from `backend/app/api/v1/tasks.py`.
- [x] T006 [US1] Register the insights router in `backend/app/main.py`: add `from app.api.v1 import insights` to imports and `app.include_router(insights.router, prefix="/api/v1")` after the conversations router.

**Checkpoint**: `GET /api/v1/insights` returns deterministic metrics with fallback insights. US1 is fully functional and testable independently.

---

## Phase 4: User Story 2 — AI-Generated Productivity Insights (Priority: P1)

**Goal**: Send computed metrics to OpenAI for summarization. AI generates a human-readable summary, recommendations, and risk flags using Structured Outputs.

**Independent Test**: Call `GET /api/v1/insights` with a valid JWT. Verify the `insights` object contains a `summary` string, a `recommendations` array, and a `risk_flags` array. Verify AI output references only provided metrics.

### Implementation for User Story 2

- [x] T007 [US2] Create `backend/app/services/insights_ai_service.py` with: (1) Module-level `AsyncOpenAI` singleton (same config as ai_service.py: `api_key=settings.openai_api_key, timeout=30.0, max_retries=0`), (2) `build_insights_system_prompt(metrics: ProductivityMetrics) -> str` function that defines the AI as a productivity analyst, includes strict rules (no hallucination, no action promises, deterministic input only, empty state handling), injects `metrics.model_dump()` as JSON, uses `json.dumps` for formatting (FR-011, FR-012, FR-013), (3) `async generate_insights(metrics: ProductivityMetrics) -> AIInsightsResponse` function that calls `client.beta.chat.completions.parse()` with `response_format=AIInsightsResponse` (FR-015), handles `.refusal` and `.parsed is None` cases, returns parsed response. This function does NOT handle errors — that's US3. Import `AIInsightsResponse` from `app.schemas.insights`.
- [x] T008 [US2] Update `backend/app/api/v1/insights.py` endpoint to integrate AI: after computing metrics, call `await generate_insights(metrics)` from insights_ai_service, use the returned `AIInsightsResponse` in the response instead of the stub fallback. The endpoint function must become `async def`. Import `generate_insights` from `app.services.insights_ai_service`.

**Checkpoint**: `GET /api/v1/insights` now returns both deterministic metrics AND AI-generated insights. AI uses Structured Outputs for schema enforcement.

---

## Phase 5: User Story 3 — Graceful Failure When AI Is Unavailable (Priority: P2)

**Goal**: When the AI service fails (timeout, connection error, rate limit, malformed response), the endpoint still returns 200 with valid metrics and fallback insights.

**Independent Test**: Call `GET /api/v1/insights` while the AI service is unavailable. Verify the response contains valid `metrics` and `insights` with `summary: "Insights temporarily unavailable"`, empty `recommendations`, and empty `risk_flags`.

### Implementation for User Story 3

- [x] T009 [US3] Add `_fallback_insights() -> AIInsightsResponse` helper function to `backend/app/services/insights_ai_service.py` that returns `AIInsightsResponse(summary="Insights temporarily unavailable", recommendations=[], risk_flags=[])` (FR-018).
- [x] T010 [US3] Add `async generate_insights_safe(metrics: ProductivityMetrics) -> AIInsightsResponse` wrapper function to `backend/app/services/insights_ai_service.py` that wraps `generate_insights()` in a try/except catching: `APITimeoutError`, `APIConnectionError`, `RateLimitError`, `APIStatusError`, and a catch-all `Exception`. Each handler logs a warning via `logging.getLogger(__name__)` and returns `_fallback_insights()`. Import all OpenAI error types from `openai` (FR-023).
- [x] T011 [US3] Update `backend/app/api/v1/insights.py` to call `generate_insights_safe(metrics)` instead of `generate_insights(metrics)`. Update import accordingly.

**Checkpoint**: Endpoint is fully resilient. AI failure → 200 with metrics + fallback. Database failure → 500 (acceptable).

---

## Phase 6: User Story 4 — User Isolation of Analytics (Priority: P1)

**Goal**: All analytics computations and AI inputs are strictly scoped to the authenticated user. No cross-user data leaks.

**Independent Test**: User A has 10 tasks, User B has 5 tasks. User A requests insights — verify `total_tasks: 10`. User B requests insights — verify `total_tasks: 5`.

### Implementation for User Story 4

- [x] T012 [US4] Verify user isolation in `backend/app/services/insights_service.py`: confirm `compute_metrics()` uses `Task.user_id == self.user_id` in the query WHERE clause (FR-028). Confirm no global/cross-user aggregation exists (FR-030). This is a code review + verification task — the InsightsService constructor pattern (`__init__(self, session, user_id)`) already enforces isolation by design, matching TaskService.
- [x] T013 [US4] Verify user isolation in `backend/app/services/insights_ai_service.py`: confirm `build_insights_system_prompt()` receives ONLY the authenticated user's `ProductivityMetrics` — no cross-user data, no user_id in the prompt, no task list (FR-029). Confirm the system prompt does not reference other users. This is a code review + verification task.

**Checkpoint**: User isolation verified across analytics computation and AI prompt construction.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Backward compatibility verification, documentation, and final validation.

- [x] T014 Verify all existing endpoints (Phase 1-6) remain unchanged: confirm `backend/app/main.py` still registers tasks, ai, and conversations routers unchanged (FR-031). Confirm no modifications to Task model in `backend/app/models/task.py` (FR-032).
- [x] T015 Update quickstart.md in `specs/007-productivity-insights/quickstart.md` if any implementation details diverged from the plan.
- [x] T016 Run syntax validation on all new and modified files: `backend/app/schemas/insights.py`, `backend/app/services/insights_service.py`, `backend/app/services/insights_ai_service.py`, `backend/app/api/v1/insights.py`, `backend/app/core/config.py`, `backend/app/main.py`, `backend/.env.example`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational (Phase 2) — creates InsightsService + endpoint
- **US2 (Phase 4)**: Depends on US1 (Phase 3) — adds AI integration to existing endpoint
- **US3 (Phase 5)**: Depends on US2 (Phase 4) — wraps AI call with error handling
- **US4 (Phase 6)**: Can start after US2 (Phase 4) — verification of existing code
- **Polish (Phase 7)**: Depends on all user stories being complete

### User Story Dependencies

- **US1 (P1)**: Independent after Foundational. Creates the core service and endpoint.
- **US2 (P1)**: Depends on US1. Adds AI layer on top of deterministic metrics.
- **US3 (P2)**: Depends on US2. Wraps AI call for resilience.
- **US4 (P1)**: Depends on US2. Verification-only (no new code). Can overlap with US3.

### Within Each User Story

- Schemas before services (Foundational phase handles this)
- Services before endpoints
- Core implementation before integration

### Parallel Opportunities

- T001 and T002 can run in parallel (config.py vs .env.example)
- US4 (verification) can run in parallel with US3 (error handling) — both depend on US2
- T014 and T015 can run in parallel in Polish phase

---

## Parallel Example: User Story 1

```bash
# Sequential (single agent):
T001 → T002 → T003 → T004 → T005 → T006

# With parallelism:
# Round 1: T001 + T002 (parallel — different files)
# Round 2: T003 (schemas — depends on config)
# Round 3: T004 (service — depends on schemas)
# Round 4: T005 (endpoint — depends on service)
# Round 5: T006 (router registration — depends on endpoint)
```

---

## Implementation Strategy

### MVP Scope: Phase 1 + Phase 2 + Phase 3 (User Story 1)

The MVP delivers deterministic metrics via `GET /api/v1/insights`. Users see all 8 computed fields immediately. AI insights are stubbed with a fallback message. This validates the analytics pipeline end-to-end before adding AI complexity.

### Incremental Delivery

1. **MVP (Phases 1-3)**: Deterministic metrics with stub insights → 6 tasks
2. **AI Integration (Phase 4)**: OpenAI Structured Outputs for insights → 2 tasks
3. **Resilience (Phase 5)**: Graceful AI fallback → 3 tasks
4. **Security Verification (Phase 6)**: User isolation audit → 2 tasks
5. **Polish (Phase 7)**: Backward compat, docs, syntax check → 3 tasks

**Total**: 16 tasks across 7 phases
