# Research: AI-Powered Task Actions

**Feature**: 004-ai-task-actions
**Date**: 2026-02-16
**Phase**: 0 (Research)

## Research Questions

### RQ-1: How to enforce structured JSON from OpenAI?

**Decision**: Use OpenAI **Structured Outputs** with `response_format` type `json_schema` and `strict: true`.

**Rationale**: Structured Outputs use constrained decoding at the token generation level, meaning the model literally cannot produce tokens that violate the schema. This is fundamentally stronger than JSON Mode (which only guarantees syntactic validity) or prompt-only enforcement (which relies on compliance).

**Alternatives considered**:

| Approach | Schema Guarantee | Verdict |
|----------|-----------------|---------|
| JSON Mode (`type: json_object`) | Valid JSON only, no schema | Rejected: AI could return any JSON shape |
| Function Calling (`tools`) | Schema enforced with `strict: true` | Rejected: designed for multi-tool selection; overkill for a single fixed schema |
| System prompt only | No guarantee | Rejected: prompt compliance is not reliable |
| **Structured Outputs** (`type: json_schema`) | **100% schema adherence via constrained decoding** | **Selected** |

**Constraints of `strict: true` mode**:
- All fields must be listed as `required` in JSON schema
- Use `Optional[T]` (nullable) rather than defaults for optional fields
- `additionalProperties: false` is enforced automatically
- `minLength`, `maxLength`, `pattern`, `format`, `minimum`, `maximum` are NOT supported by OpenAI schema; these validations MUST happen in the application-layer Pydantic validation pass

---

### RQ-2: Which Python library and usage pattern?

**Decision**: Use the official `openai` Python package (v1.40+) with `AsyncOpenAI` client and `client.beta.chat.completions.parse()` with Pydantic models.

**Rationale**:
- First-class Pydantic integration: define Pydantic models that serve as both OpenAI schema constraints AND application validation
- `AsyncOpenAI` avoids blocking FastAPI's event loop
- `.parse()` returns typed Pydantic objects directly (no manual `json.loads()`)
- The `openai` package uses `httpx` internally; wrapping with raw `httpx` would re-implement existing features for no benefit
- Single new dependency: `openai>=1.40.0`

**Alternatives rejected**:
- Raw `httpx`: Re-implements all SDK features (auth, retry, error types, schema parsing) for no benefit
- `litellm` / `langchain`: Abstraction layers over multiple providers; unnecessary complexity for OpenAI-only use case
- Synchronous `OpenAI` client: Would block the FastAPI async event loop

**Usage pattern**:
```python
from openai import AsyncOpenAI

client = AsyncOpenAI(api_key=settings.openai_api_key, timeout=30.0, max_retries=0)

completion = await client.beta.chat.completions.parse(
    model="gpt-4o",
    messages=[...],
    response_format=AIActionResponse,  # Pydantic model
)
result = completion.choices[0].message.parsed  # Typed AIActionResponse
```

---

### RQ-3: System prompt strategy

**Decision**: Use a structured system prompt that defines the JSON contract AND injects the user's task list as context. Combined with `response_format` (belt-and-suspenders).

**Rationale**: `response_format` guarantees the *structure*, the system prompt guides the *semantics* (what values to place in each field, when to use each action type, how to handle ambiguity).

**System prompt requirements** (mapped to spec FRs):
- FR-019: Define assistant role as task management helper
- FR-020: Instruct AI to respond in the defined JSON schema
- FR-021: Forbid hallucinating task IDs
- FR-022: Restrict actions to supported types
- FR-023: Inject user's current tasks as context
- FR-024: Forbid referencing tasks not in injected context

**Approach**: Build the system prompt dynamically per-request by:
1. Setting the role and response format instructions
2. Defining the action type rules (create, update, complete, null)
3. Injecting the user's tasks as a formatted list with IDs, titles, and completion status
4. Explicitly instructing: "Only reference task IDs from the list above"

---

### RQ-4: Error handling for AI failures

**Decision**: Multi-layer error handling strategy.

**Rationale**: Even with Structured Outputs, several failure modes exist that must be handled gracefully.

**Error layers**:

| Layer | Error | Response | Spec FR |
|-------|-------|----------|---------|
| 1 | AI refusal (safety filter) | 200 with friendly message, action null | FR-035 |
| 2 | Parsed result is None | 500 "Unable to process" | FR-030 |
| 3 | Application validation failure | 400/403/404 per type | FR-031/032/033 |
| 4 | `APITimeoutError` | 503 "AI service timed out" | FR-034 |
| 5 | `APIConnectionError` | 503 "AI service unavailable" | FR-034 |
| 6 | `RateLimitError` | 503 "AI service overloaded" | FR-034 |
| 7 | `APIStatusError` | 503 "AI service error" | FR-034 |
| 8 | Unexpected exception | 500 generic message | FR-030 |

**Rule**: No stack traces, API keys, or internal config in any error response (FR-030, NFR-003).

---

### RQ-5: Timeout handling

**Decision**: Configure 30-second timeout on `AsyncOpenAI` client with `max_retries=0`.

**Rationale**:
- NFR-002 mandates: "requests exceeding 30 seconds MUST timeout gracefully"
- Default OpenAI SDK timeout is 600 seconds (10 minutes) — unacceptable for user-facing endpoint
- `max_retries=0` prevents retry-induced latency multiplication (default is 2 retries with backoff)
- `APITimeoutError` is caught and returned as 503

**Client lifecycle**: Create `AsyncOpenAI` as a module-level singleton (not per-request) to reuse connection pools.

---

### RQ-6: OpenAI model selection

**Decision**: Use `gpt-4o` as the default model, configurable via environment variable.

**Rationale**:
- `gpt-4o` supports Structured Outputs with `strict: true`
- Best balance of capability, speed, and cost for task interpretation
- Making it configurable allows switching to `gpt-4o-mini` for cost savings or future models without code changes

---

### RQ-7: Validation layer design

**Decision**: Two-phase validation: OpenAI Structured Outputs enforces schema shape, application-layer Pydantic validates business rules.

**Rationale**: OpenAI's `strict: true` mode does NOT support `minLength`, `maxLength`, or other value constraints in the schema. Therefore:

**Phase 1 (OpenAI)**: Guarantees correct JSON structure (field names, types, nullable, enum values)
**Phase 2 (Application)**: Validates business rules:
- `title` length (1-255 characters, per Spec 002 FR-006)
- `task_id` exists in database
- `task_id` belongs to authenticated user
- `update` action has at least one field to change
- Consistency: `action.type` is null ↔ `action.payload` is null

---

## Dependency Summary

**New dependency**: `openai>=1.40.0` (brings `httpx` as transitive dependency)
**New environment variable**: `OPENAI_API_KEY` (required), `OPENAI_MODEL` (optional, default `gpt-4o`)
**Config change**: Add `openai_api_key` and `openai_model` to `Settings` class in `app/core/config.py`

## Key Architectural Decisions

| Decision | Choice | Spec Alignment |
|----------|--------|----------------|
| JSON enforcement | Structured Outputs (`strict: true`) | FR-005, FR-012 |
| Python client | `openai` package with `AsyncOpenAI` | NFR-001 (stateless), NFR-002 (timeout) |
| System prompt | Dynamic construction with task context injection | FR-019 through FR-024 |
| Error handling | Multi-layer catch with typed exceptions | FR-029 through FR-035 |
| Timeout | 30s, no retries | NFR-002 |
| Validation | Two-phase: OpenAI schema + application rules | FR-011 through FR-018 |
| Architecture | AI Service → Validator → Executor (3 layers) | FR-025 through FR-028 |
