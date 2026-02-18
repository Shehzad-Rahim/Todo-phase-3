# Feature Specification: AI Productivity Insights Engine

**Feature Branch**: `007-productivity-insights`
**Created**: 2026-02-17
**Status**: Draft
**Input**: Phase 7 introduces an AI-powered Productivity Insights Engine that analyzes user task history, generates structured productivity insights, provides prioritization recommendations, and detects patterns — all while maintaining strict user isolation and stateless authentication. The AI remains advisory only and must not modify tasks.

## Problem Statement

Users accumulate task data over time but have no visibility into their productivity patterns, completion trends, or potential risks like growing backlogs. Phase 7 introduces a Productivity Insights Engine that computes deterministic analytics from the user's task history and uses AI to generate human-readable summaries, actionable recommendations, and risk flags. The AI is strictly advisory — it reads computed metrics but never modifies tasks or invents data.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - View Deterministic Task Metrics (Priority: P1)

An authenticated user requests their productivity insights. The system computes accurate, deterministic metrics from the user's task history — including total tasks, completed/pending counts, completion rate, average completion time, creation trends, and most active weekday — and returns them in a structured format.

**Why this priority**: Deterministic metrics are the foundation. They must be accurate and user-scoped before AI can summarize them. This story delivers standalone value even without AI insights.

**Independent Test**: Call `GET /api/v1/insights` with a valid JWT. Verify the `metrics` object contains all 8 computed fields with correct values that match direct database queries.

**Acceptance Scenarios**:

1. **Given** an authenticated user with 20 tasks (12 completed, 8 pending, 3 pending beyond the overdue threshold), **When** they request insights, **Then** the response contains `total_tasks: 20`, `completed_tasks: 12`, `pending_tasks: 8`, `overdue_tasks: 3`, `completion_rate: 60.0`.
2. **Given** an authenticated user with completed tasks, **When** metrics are computed, **Then** `average_completion_time_days` reflects the average elapsed time between `created_at` and `updated_at` for all completed tasks.
3. **Given** an authenticated user with tasks created across multiple days, **When** metrics are computed, **Then** `tasks_per_day` reflects the average tasks created per day within the configured trend window.
4. **Given** an authenticated user with tasks created on various weekdays, **When** metrics are computed, **Then** `most_active_weekday` returns the weekday name (e.g., "Monday") when the most tasks were created.
5. **Given** an authenticated user with zero tasks, **When** they request insights, **Then** the response contains `total_tasks: 0`, `completion_rate: 0.0`, `average_completion_time_days: 0.0`, `tasks_per_day: 0.0`, `most_active_weekday: "None"`.

---

### User Story 2 - AI-Generated Productivity Insights (Priority: P1)

After computing deterministic metrics, the system sends them to the AI for summarization. The AI generates a human-readable summary, a list of actionable recommendations, and risk flags — all strictly aligned with the provided metrics.

**Why this priority**: AI insights are the core differentiator. They transform raw numbers into actionable guidance. Combined with US1's metrics, this completes the primary value proposition.

**Independent Test**: Call `GET /api/v1/insights` with a valid JWT. Verify the `insights` object contains a `summary` string, a `recommendations` array, and a `risk_flags` array. Verify the AI output references only metrics present in the `metrics` object.

**Acceptance Scenarios**:

1. **Given** computed metrics for a user, **When** the AI generates insights, **Then** the response includes a `summary` string describing the user's productivity.
2. **Given** computed metrics showing a low completion rate (< 50%), **When** the AI generates insights, **Then** `recommendations` includes at least one actionable suggestion related to improving completion.
3. **Given** computed metrics showing a high overdue count (> 30% of pending tasks), **When** the AI generates insights, **Then** `risk_flags` includes a flag about backlog risk.
4. **Given** computed metrics, **When** the AI generates insights, **Then** the AI does not invent metrics not present in the input, does not reference tasks by ID, and does not claim to have modified any data.
5. **Given** a user with zero tasks, **When** the AI generates insights, **Then** the summary acknowledges the empty state and recommendations suggest getting started.

---

### User Story 3 - Graceful Failure When AI Is Unavailable (Priority: P2)

If the AI service fails (timeout, connection error, rate limit, or malformed response), the system still returns the deterministic metrics with an empty or default insights section. The endpoint never fails entirely due to AI issues.

**Why this priority**: Resilience is critical. Users should always see their metrics even when the AI layer is unavailable.

**Independent Test**: Call `GET /api/v1/insights` while the AI service is unavailable (mocked). Verify the response contains valid `metrics` and that `insights` contains a fallback summary indicating insights are temporarily unavailable.

**Acceptance Scenarios**:

1. **Given** an authenticated user, **When** the AI service times out, **Then** the response contains valid `metrics` and `insights` with `summary: "Insights temporarily unavailable"`, empty `recommendations`, and empty `risk_flags`.
2. **Given** an authenticated user, **When** the AI returns malformed JSON, **Then** the response contains valid `metrics` and the same fallback insights structure.
3. **Given** an authenticated user, **When** the AI is rate-limited, **Then** the endpoint returns 200 with valid metrics and fallback insights (not 503).

---

### User Story 4 - User Isolation of Analytics (Priority: P1)

All analytics computations and AI inputs are strictly scoped to the authenticated user. No cross-user data leaks into metrics, AI prompts, or responses.

**Why this priority**: Security is non-negotiable. The analytics engine introduces a new data aggregation path that must be locked down.

**Independent Test**: User A has 10 tasks, User B has 5 tasks. User A requests insights — verify `total_tasks: 10`. User B requests insights — verify `total_tasks: 5`. Neither user's data leaks into the other's response.

**Acceptance Scenarios**:

1. **Given** User A has 10 tasks and User B has 5 tasks, **When** User A requests insights, **Then** `total_tasks` is 10 and User B's data is absent.
2. **Given** the analytics service computes metrics, **When** executing SQL queries, **Then** all queries include a `WHERE user_id = :authenticated_user_id` filter.
3. **Given** the AI receives metrics, **When** the prompt is constructed, **Then** only the authenticated user's metrics are included — no cross-user aggregates.

---

### Edge Cases

- What happens when a user has zero tasks? The system returns all metrics as zero/default values. The AI generates a summary acknowledging the empty state.
- What happens when all tasks are completed? Completion rate is 100%, overdue count is 0, and the AI provides positive reinforcement.
- What happens when the AI returns extra fields not in the expected schema? The validation layer strips unexpected fields and returns only the defined schema.
- What happens when the trend window is shorter than the user's task history? Only tasks within the configured window are counted for `tasks_per_day`.
- What happens when the AI hallucinates a metric value? The validation layer ensures the AI's output is the `insights` section only — deterministic metrics are computed independently and never overridden by AI output.
- What happens with a large dataset (1000+ tasks)? Queries must use indexed columns (`user_id`, `is_completed`) for acceptable performance.
- What happens when `updated_at` equals `created_at` for a completed task (e.g., completed immediately)? Average completion time correctly accounts for zero-duration completions.
- What happens when an unauthenticated user calls the endpoint? The system returns 401 Unauthorized.

## Requirements *(mandatory)*

### Functional Requirements

**Analytics Computation**
- **FR-001**: System MUST compute total task count for the authenticated user.
- **FR-002**: System MUST compute completed task count (where `is_completed = true`).
- **FR-003**: System MUST compute pending task count (where `is_completed = false`).
- **FR-004**: System MUST compute overdue task count — pending tasks whose age (`now - created_at`) exceeds a configurable threshold (default: 7 days).
- **FR-005**: System MUST compute completion rate as `(completed_tasks / total_tasks) * 100`, returning `0.0` when total is zero.
- **FR-006**: System MUST compute average completion time in days as the mean of `(updated_at - created_at)` for all completed tasks, returning `0.0` when no completed tasks exist.
- **FR-007**: System MUST compute tasks created per day as the average daily task creation count within a configurable trend window (default: 30 days).
- **FR-008**: System MUST identify the most active weekday — the day of the week when the most tasks were created, returning `"None"` when no tasks exist.
- **FR-009**: All metric computations MUST be performed via deterministic database queries or Python arithmetic — the AI MUST NOT compute any core metrics.
- **FR-010**: All analytics queries MUST filter by the authenticated user's `user_id`.

**AI Insights Generation**
- **FR-011**: System MUST construct a structured prompt containing the computed metrics and send it to the AI for summarization.
- **FR-012**: The AI prompt MUST define the assistant as a productivity analyst and instruct it to return structured JSON.
- **FR-013**: The AI prompt MUST forbid hallucinated metrics and require alignment with provided data.
- **FR-014**: The AI response MUST be parsed as structured JSON with fields: `summary` (string), `recommendations` (array of strings), `risk_flags` (array of strings).
- **FR-015**: System MUST use OpenAI Structured Outputs to enforce the response schema at the token level.
- **FR-016**: The AI MUST NOT access the database directly, modify tasks, or override deterministic metric values.

**Validation**
- **FR-017**: System MUST validate the AI response against the expected schema before including it in the endpoint response.
- **FR-018**: If validation fails, the system MUST return fallback insights (`summary: "Insights temporarily unavailable"`, empty arrays for recommendations and risk_flags).

**API Endpoint**
- **FR-019**: System MUST expose `GET /api/v1/insights` requiring JWT authentication.
- **FR-020**: The endpoint MUST return a JSON response with two top-level objects: `metrics` (deterministic) and `insights` (AI-generated).
- **FR-021**: The endpoint response MUST match the defined schema: metrics contains 8 fields, insights contains 3 fields.

**Error Handling**
- **FR-022**: Missing or invalid JWT MUST return 401 Unauthorized with structured JSON error.
- **FR-023**: AI service failure (timeout, connection, rate limit, status error) MUST NOT cause the endpoint to return an error status — the system MUST return 200 with valid metrics and fallback insights.
- **FR-024**: Analytics computation failure MUST return 500 Internal Server Error with a structured JSON error (no stack traces).
- **FR-025**: All error responses MUST be structured JSON with a `detail` field.

**Configuration**
- **FR-026**: The overdue task threshold MUST be configurable via environment variable `INSIGHTS_OVERDUE_THRESHOLD_DAYS` with default 7.
- **FR-027**: The trend window for tasks-per-day MUST be configurable via environment variable `INSIGHTS_TREND_WINDOW_DAYS` with default 30.

**Security**
- **FR-028**: All analytics queries MUST be scoped by authenticated user's `user_id` — no cross-user aggregation.
- **FR-029**: The AI prompt MUST contain only the authenticated user's metrics — no other user data.
- **FR-030**: No global or cross-user statistics MUST be computed or exposed.

**Backward Compatibility**
- **FR-031**: All existing endpoints (Phase 1-6) MUST remain unchanged and fully functional.
- **FR-032**: No modifications to the Task model schema are required — analytics use existing fields only.

### Key Entities

- **Task** (unchanged from Phase 2): The source of truth for all analytics. Fields used: `user_id`, `is_completed`, `created_at`, `updated_at`. No schema changes.
- **Productivity Metrics** (computed, not persisted): A structured object of 8 deterministic values derived from the user's tasks. Computed fresh on every request (stateless).
- **AI Insights** (computed, not persisted): A structured object of 3 AI-generated fields (summary, recommendations, risk_flags). Generated fresh on every request.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An authenticated user receives both deterministic metrics and AI insights in a single API call, with all 8 metric fields and 3 insight fields populated.
- **SC-002**: Deterministic metrics are verifiably accurate — computed values match direct database query results for any user's task set.
- **SC-003**: When the AI service is unavailable, the endpoint still returns 200 with valid metrics and fallback insights — zero downtime for the metrics portion.
- **SC-004**: 100% of analytics queries are scoped by `user_id` — no cross-user data is ever included in metrics or AI prompts.
- **SC-005**: The endpoint responds within 3 seconds under typical load (including AI call latency).
- **SC-006**: The AI does not modify any database records, invent metrics, or reference data not provided in the prompt.
- **SC-007**: All existing endpoints (Phase 1-6) continue to function identically — zero regressions.
- **SC-008**: A user with zero tasks receives valid default metrics and a contextually appropriate AI summary.

## Scope

### In Scope

- Analytics service layer computing 8 deterministic metrics from the Task table
- AI insights service for summarizing metrics and generating recommendations
- Validation layer for AI response schema enforcement
- `GET /api/v1/insights` endpoint with JWT authentication
- Configurable overdue threshold and trend window via environment variables
- Graceful fallback when AI is unavailable
- User isolation on all analytics queries and AI prompts

### Out of Scope

- Cross-user benchmarking or leaderboards
- Public dashboards
- Real-time streaming or WebSocket delivery
- Autonomous task modification by AI
- Predictive ML models beyond LLM summarization
- Background cron jobs or scheduled analytics
- Frontend UI for insights (backend only for this spec)
- Task model schema changes (uses existing fields only)
- Historical insights storage or trend comparison over time
- Delete task via AI (consistent with prior spec scopes)

## Assumptions

- Authentication system from Spec 001 is fully operational.
- Task CRUD API from Spec 002 is fully operational with the existing Task model (UUID id, user_id, title, is_completed, created_at, updated_at).
- "Overdue" is defined as a pending task older than a configurable threshold (default 7 days from `created_at`), since the Task model does not have a `due_date` field.
- "Average completion time" is derived from `updated_at - created_at` for completed tasks, since `updated_at` is set when `toggle_complete` is called.
- The OpenAI API (`gpt-4o` with Structured Outputs) is available and the existing `AsyncOpenAI` client can be reused.
- Metrics are computed fresh on every request (not cached) — consistent with the stateless server principle.
- The trend window for `tasks_per_day` counts tasks where `created_at` falls within the window period.

## Dependencies

- **Spec 001** (Cross-Service Authentication): JWT validation, `get_current_user_id` utility.
- **Spec 002** (Task CRUD API): Task model, database operations, existing indexed fields.
- **OpenAI Chat Completions API**: For AI insights generation (existing from Phase 4).
- **Environment variable** `OPENAI_API_KEY` (existing).
- **Environment variable** `INSIGHTS_OVERDUE_THRESHOLD_DAYS` (new, default 7).
- **Environment variable** `INSIGHTS_TREND_WINDOW_DAYS` (new, default 30).
