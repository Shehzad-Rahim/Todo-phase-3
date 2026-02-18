# Research: AI Productivity Insights Engine

**Feature**: 007-productivity-insights | **Date**: 2026-02-17

## RQ-1: Analytics Computation via SQLModel/SQLAlchemy

**Question**: How to compute aggregate metrics (COUNT, AVG, GROUP BY weekday) using SQLModel/SQLAlchemy against the existing Task model?

**Findings**:

The existing codebase uses `sqlmodel.select()` with `.where()` clauses for all queries (see `task_service.py`, `conversation_service.py`). For analytics, we need aggregate functions from SQLAlchemy's `func` module.

**Approach — Python-side aggregation over fetched tasks**:

Since the Task model has a `user_id` index and typical per-user datasets are small (< 10K tasks), the simplest approach is:

1. Fetch all user tasks in a single query: `select(Task).where(Task.user_id == user_id)`
2. Compute all 8 metrics in Python from the in-memory list

This avoids complex SQL aggregation while leveraging the existing indexed `user_id` column. For the 8 metrics:

| Metric | Computation |
|--------|-------------|
| `total_tasks` | `len(tasks)` |
| `completed_tasks` | `sum(1 for t in tasks if t.is_completed)` |
| `pending_tasks` | `total - completed` |
| `overdue_tasks` | `sum(1 for t in tasks if not t.is_completed and age > threshold)` |
| `completion_rate` | `(completed / total) * 100` or `0.0` |
| `avg_completion_time_days` | Mean of `(t.updated_at - t.created_at).total_seconds() / 86400` for completed tasks |
| `tasks_per_day` | Count tasks in trend window / window days |
| `most_active_weekday` | `Counter(t.created_at.weekday() for t in tasks).most_common(1)` |

**Why Python-side over SQL aggregation**:
- Single query per user (one round-trip vs. 4+ aggregate queries)
- Simpler code, easier to test
- No raw SQL needed (stays within SQLModel's typed interface)
- Performance is acceptable for < 10K tasks per user
- Consistent with existing service patterns (fetch all, filter in Python)

**Indexed columns used**: `user_id` (indexed in Task model, line 20 of task.py)

---

## RQ-2: OpenAI Structured Outputs for Insights

**Question**: Can the existing `client.beta.chat.completions.parse()` pattern be reused for a new `AIInsightsResponse` model?

**Findings**:

**YES — fully reusable**. The existing pattern in `ai_service.py` (lines 100-104):

```python
completion = await client.beta.chat.completions.parse(
    model=settings.openai_model,
    messages=messages,
    response_format=AIActionResponse,
)
```

Simply swap `AIActionResponse` → `AIInsightsResponse` (a new Pydantic model). The `AsyncOpenAI` client singleton handles multiple response formats without changes.

**Key constraints from Phase 004**:
- OpenAI's `strict: true` requires all fields listed as `required`
- Use `Optional[T]` only for nullable fields
- Value constraints (`minLength`, etc.) NOT supported by OpenAI schema — validate in Pydantic
- `additionalProperties: false` auto-enforced

**New Pydantic model structure**:
```python
class AIInsightsResponse(BaseModel):
    summary: str
    recommendations: list[str]
    risk_flags: list[str]
```

All fields required (non-optional) to guarantee the AI always returns them.

---

## RQ-3: System Prompt for Productivity Analyst

**Question**: What system prompt structure prevents hallucination while enabling useful insights?

**Findings**:

Multi-layer defense based on Phase 004 patterns:

1. **Role definition**: "You are a productivity analyst" (narrow scope)
2. **Output format enforcement**: JSON schema described in prompt + Structured Outputs
3. **Strict data boundary**: "Base ALL insights ONLY on metrics provided below"
4. **Negative examples**: Explicitly show what NOT to output
5. **No-action guarantee**: "Do NOT claim to modify tasks or access databases"

The prompt receives ONLY the 8 deterministic metrics (no task list, no IDs, no titles). This eliminates the attack surface for hallucinated task references.

---

## RQ-4: AsyncOpenAI Client Reuse

**Question**: Should insights use the same client singleton or create a new one?

**Findings**:

**Reuse pattern** — create a module-level singleton in the new `insights_ai_service.py`, identical to `ai_service.py` (line 12-17). The `AsyncOpenAI` client uses `httpx` connection pools internally; singletons maximize pool reuse.

The insights service can either:
- Import client from `ai_service` (tighter coupling)
- Create its own singleton (independent, preferred — same pattern, no coupling)

Decision: **Own singleton** — cleaner separation between Phase 4 and Phase 7 concerns.

---

## RQ-5: Graceful Fallback on AI Failure

**Question**: How to ensure the endpoint always returns 200 with metrics even when AI fails?

**Findings**:

**Two-phase response construction**:

1. **Phase A (deterministic, always succeeds)**: Compute `ProductivityMetrics` from database
2. **Phase B (AI, may fail)**: Generate `AIInsights` with try/except wrapping ALL OpenAI errors

Error mapping (from `openai` SDK):

| Exception | Cause | Action |
|-----------|-------|--------|
| `APITimeoutError` | Request > 30s | Fallback insights |
| `APIConnectionError` | Network failure | Fallback insights |
| `RateLimitError` | 429 from OpenAI | Fallback insights |
| `APIStatusError` | 4xx/5xx from OpenAI | Fallback insights |
| `.refusal` is truthy | Safety filter | Fallback insights |
| `.parsed` is None | Malformed response | Fallback insights |

Fallback structure: `summary: "Insights temporarily unavailable"`, `recommendations: []`, `risk_flags: []`

**Critical**: Database failures (Phase A) → 500 error. AI failures (Phase B) → 200 with fallback. This matches FR-023 and FR-024.

---

## RQ-6: Configuration Pattern

**Question**: How to add `INSIGHTS_OVERDUE_THRESHOLD_DAYS` and `INSIGHTS_TREND_WINDOW_DAYS` to the Settings class?

**Findings**:

Follow the existing pattern in `config.py` (line 40-42):
```python
openai_model: str = "gpt-4o"
openai_embedding_model: str = "text-embedding-3-small"
conversation_memory_window: int = 10
```

Add two new settings with defaults:
```python
insights_overdue_threshold_days: int = 7
insights_trend_window_days: int = 30
```

The `class Config: extra = "ignore"` setting (line 44-45) means unrecognized env vars are safely ignored. No `.env` changes required unless the user wants non-default values.
