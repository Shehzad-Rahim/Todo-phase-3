# Data Model: AI-Powered Task Actions

**Feature**: 004-ai-task-actions
**Date**: 2026-02-16
**Phase**: 1 (Design)

## Entities

### Existing: Task (from Spec 002 — no changes)

The Task model is defined in `backend/app/models/task.py` and remains unchanged.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| `id` | UUID | Primary key, auto-generated | `uuid.uuid4` |
| `user_id` | string | Required, indexed | From JWT `sub` claim |
| `title` | string | Required, max 255 chars | `min_length=1` on API input |
| `is_completed` | boolean | Default: false | Toggled via complete action |
| `created_at` | datetime | Auto-populated | Set on creation |
| `updated_at` | datetime | Auto-populated | Updated on any mutation |

**No new database tables are introduced by this feature.** All AI actions operate on the existing `task` table via the existing `TaskService`.

---

## Request/Response Schemas (New)

### AIActionRequest (Pydantic — API Input)

Represents the user's natural language message submitted to the AI endpoint.

| Field | Type | Required | Constraints |
|-------|------|----------|-------------|
| `message` | string | Yes | min 1 char, max 10,000 chars |

---

### AIActionResponse (Pydantic — API Output & OpenAI Schema)

This model serves dual purpose:
1. **OpenAI `response_format`**: Constrains the AI to produce this exact structure
2. **API response body**: Returned directly to the client

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `reply` | string | Yes | Natural language response to the user |
| `action` | Action | Yes | Task action to execute (may be null-type) |

---

### Action (Pydantic — Nested in AIActionResponse)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | enum or null | Yes | `"create"`, `"update"`, `"complete"`, or `null` |
| `payload` | ActionPayload or null | Yes | Action parameters, or `null` when type is null |

**Invariant**: `type` is null ↔ `payload` is null. Both must be null together or both non-null.

---

### ActionPayload (Pydantic — Nested in Action)

A union-style payload where required fields depend on the action type.

| Field | Type | Required | Used By | Constraints |
|-------|------|----------|---------|-------------|
| `task_id` | string (UUID) or null | Conditional | update, complete | Must exist in DB, must belong to user |
| `title` | string or null | Conditional | create, update | 1-255 chars (validated in app layer) |
| `description` | string or null | Optional | create, update | No length constraint defined |

**Per-action required fields**:

| Action Type | `task_id` | `title` | `description` |
|-------------|-----------|---------|---------------|
| `create` | Not used (null) | Required | Optional |
| `update` | Required | Optional* | Optional* |
| `complete` | Required | Not used (null) | Not used (null) |
| `null` | N/A (payload is null) | N/A | N/A |

*For `update`: at least one of `title` or `description` MUST be provided.

---

## Validation Rules

### Schema Validation (enforced by OpenAI Structured Outputs)

- Response is valid JSON matching `AIActionResponse` schema
- `action.type` is one of: `"create"`, `"update"`, `"complete"`, `null`
- All declared fields present with correct types

### Application Validation (enforced in validation layer)

| Rule | Error Code | Spec FR |
|------|-----------|---------|
| `message` length 1-10,000 chars | 400 | FR-018 |
| `title` length 1-255 chars | 400 | FR-017 |
| `task_id` exists in database | 404 | FR-013 |
| `task_id` belongs to authenticated user | 403 | FR-014, FR-015 |
| `update` has at least one change field | 400 | FR-008 |
| `type` null ↔ `payload` null consistency | 400 | FR-006 |
| JWT valid before AI processing | 401 | FR-011 |

---

## State Transitions

This feature does not introduce new state machines. It invokes existing state transitions on the Task entity:

| AI Action | Task State Change | Via |
|-----------|-------------------|-----|
| `create` | (none) → new Task | `TaskService.create_task()` |
| `update` | existing Task → modified title/description | `TaskService.update_task()` |
| `complete` | `is_completed: false` → `is_completed: true` | `TaskService.toggle_complete()` |

**Note**: The spec scopes `complete` to marking tasks done only (not toggling back to incomplete). The existing `TaskService.toggle_complete()` method flips the boolean, so the validation layer should verify the task is not already completed before invoking it, OR accept idempotent "already complete" as a success.

---

## Configuration (New)

Added to `app/core/config.py` Settings class:

| Variable | Type | Required | Default | Description |
|----------|------|----------|---------|-------------|
| `OPENAI_API_KEY` | string | Yes | (none) | OpenAI API key |
| `OPENAI_MODEL` | string | No | `gpt-4o` | Model to use for AI actions |
