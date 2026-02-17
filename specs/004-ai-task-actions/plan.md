# Implementation Plan: AI-Powered Task Actions

**Branch**: `004-ai-task-actions` | **Date**: 2026-02-16 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/004-ai-task-actions/spec.md`

## Summary

Add a `POST /api/v1/ai/action` endpoint that accepts natural language messages, interprets task intent via OpenAI Structured Outputs, validates actions against the database, and executes task mutations (create, update, complete). The AI is treated as an untrusted component; all output is validated by a dedicated backend layer before any database write occurs. The implementation adds four new backend modules following a three-layer pipeline: AI Service → Validator → Executor.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI, SQLModel, openai>=1.40.0 (new), pydantic, pyjwt
**Storage**: Neon Serverless PostgreSQL (existing, no schema changes)
**Testing**: pytest (contract + integration tests)
**Target Platform**: Linux server (containerized)
**Project Type**: Web application (backend only for this spec)
**Performance Goals**: AI response within 30 seconds (NFR-002); non-AI validation < 100ms
**Constraints**: Stateless endpoint (no session/memory), 30s timeout on OpenAI calls, 10KB message limit
**Scale/Scope**: Single-user personal todo app; task list small enough for system prompt injection

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Layered Architecture | PASS | AI endpoint lives in Chat API layer; uses three-layer internal pipeline (service/validator/executor). No layer bypass. |
| II. Stateless Server | PASS | No session storage, no conversation memory, no in-process caching. Each request is independent. |
| III. Authentication Model | PASS | JWT validated via existing `get_current_user_id` before AI processing (FR-011). Bearer token only. |
| IV. MCP Tool Contract Rules | N/A | This spec does not introduce MCP tools. Future specs (5+) will use MCP for the agent layer. |
| V. Agent Behavior Rules | PARTIAL | This spec implements a precursor to the full agent layer. Uses OpenAI API directly (not OpenAI Agents SDK) as a stepping stone. The validation layer enforces deterministic behavior. |
| VI. Conversation Engine Rules | N/A | This spec is stateless per-request; conversation persistence is out of scope. |
| VII. Spec Separation | PASS | Spec 004 defines one boundary: the AI action endpoint pipeline. No overlap with existing specs. |
| VIII. Database Integrity | PASS | No new tables. Reuses existing Task model with user_id ownership. All queries scoped by user. |
| IX. Error Handling | PASS | All error paths return structured JSON. No stack traces. Mapped in research.md error layer table. |
| X. NL Command Interpretation | PASS | Create/update/complete intent mapping defined in system prompt and validated. Ambiguity triggers clarification. |
| XI. Development Workflow | PASS | Following spec → plan → tasks → implement workflow. |
| XII. Prohibited Practices | PASS | No in-memory state, no hardcoded user IDs, no direct DB writes from AI, spec precedes implementation. |
| XIII. Scalability | PASS | Stateless endpoint, no sticky sessions, restart-safe. |
| XIV. Determinism | PASS | AI output is validated; only valid, verified actions reach the database. Tool_calls (AI decisions) are traceable via the structured response. |
| XV. Deliverable Structure | PASS | Code goes in `/backend/app/`. Spec in `/specs/004-ai-task-actions/`. |

**Constitution V note**: The constitution specifies "OpenAI Agents SDK" for the Agent Layer (Spec 5). This spec (004) implements a simpler AI integration using the OpenAI Chat Completions API with Structured Outputs. This is intentional — Spec 004 provides the validated action pipeline that Spec 5 (Agent Layer) will later use as its execution backend. No constitution violation; this is a building block.

## Project Structure

### Documentation (this feature)

```text
specs/004-ai-task-actions/
├── plan.md              # This file
├── spec.md              # Feature specification
├── research.md          # Phase 0 research findings
├── data-model.md        # Phase 1 data model
├── quickstart.md        # Phase 1 quickstart guide
├── contracts/
│   └── ai-action.yaml   # Phase 1 OpenAPI contract
├── checklists/
│   └── requirements.md  # Spec quality checklist
└── tasks.md             # Phase 2 output (/sp.tasks)
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── tasks.py          # Existing (unchanged)
│   │       └── ai.py             # NEW: AI action route handler
│   ├── auth/
│   │   ├── __init__.py           # Existing (unchanged)
│   │   └── dependencies.py       # Existing (unchanged)
│   ├── core/
│   │   ├── config.py             # MODIFIED: add openai_api_key, openai_model
│   │   └── database.py           # Existing (unchanged)
│   ├── models/
│   │   ├── __init__.py           # Existing (unchanged)
│   │   └── task.py               # Existing (unchanged)
│   ├── schemas/
│   │   └── ai.py                 # NEW: Pydantic schemas for AI request/response
│   ├── services/
│   │   ├── __init__.py           # MODIFIED: export new services
│   │   ├── task_service.py       # Existing (unchanged)
│   │   ├── ai_service.py         # NEW: system prompt + OpenAI call
│   │   ├── ai_validator.py       # NEW: schema + ownership validation
│   │   └── ai_executor.py        # NEW: task action execution
│   └── main.py                   # MODIFIED: register AI router
└── requirements.txt              # MODIFIED: add openai>=1.40.0
```

**Structure Decision**: Web application structure (backend only). All new code goes in the existing `backend/app/` directory following established patterns. Four new files, three modified files.

### File Purposes

| File | Role | Constitution Alignment |
|------|------|----------------------|
| `api/v1/ai.py` | Route handler — orchestrates pipeline | FR-028: handlers orchestrate only |
| `schemas/ai.py` | Pydantic models — dual use (OpenAI + API) | FR-005: structured output schema |
| `services/ai_service.py` | AI Service — prompt + OpenAI call | FR-025: dedicated AI service layer |
| `services/ai_validator.py` | Validation — schema + ownership | FR-026: dedicated validation layer |
| `services/ai_executor.py` | Executor — DB operations via TaskService | FR-027: dedicated executor layer |
| `core/config.py` | Settings — new env vars | Secret management via env vars |
| `main.py` | App — register new router | Standard FastAPI pattern |

## Request Flow

```
POST /api/v1/ai/action
        │
        ▼
┌─── Route Handler (ai.py) ───┐
│  1. Extract JWT → user_id    │
│  2. Validate message length  │
│  3. Call AI Service           │
│  4. Call Validator            │
│  5. Call Executor             │
│  6. Return response           │
└──────────────────────────────┘
        │
        ├──(step 3)──▶ AI Service (ai_service.py)
        │                 ├─ Fetch user tasks from DB
        │                 ├─ Build system prompt with task context
        │                 ├─ Call OpenAI with Structured Outputs
        │                 └─ Return parsed AIActionResponse
        │
        ├──(step 4)──▶ Validator (ai_validator.py)
        │                 ├─ Check type/payload consistency
        │                 ├─ Validate title length (1-255)
        │                 ├─ Verify task_id exists (if applicable)
        │                 ├─ Verify task_id ownership (if applicable)
        │                 └─ Return validated action or error
        │
        └──(step 5)──▶ Executor (ai_executor.py)
                          ├─ create → TaskService.create_task()
                          ├─ update → TaskService.update_task()
                          ├─ complete → TaskService.toggle_complete()
                          └─ null → no-op (return reply only)
```

## Key Technical Decisions

| Decision | Choice | Rationale | Reference |
|----------|--------|-----------|-----------|
| JSON enforcement | OpenAI Structured Outputs (`strict: true`) | Constrained decoding guarantees schema compliance at token level | research.md RQ-1 |
| Python client | `openai` package, `AsyncOpenAI`, `.parse()` | First-class Pydantic support, async, typed responses | research.md RQ-2 |
| System prompt | Dynamic construction with task context | Belt-and-suspenders: schema enforces structure, prompt guides semantics | research.md RQ-3 |
| Timeout | 30s, `max_retries=0` | NFR-002 mandate; fast failure over retry-induced latency | research.md RQ-5 |
| Model | `gpt-4o`, configurable via env var | Best capability/speed/cost balance; swappable without code change | research.md RQ-6 |
| Validation | Two-phase: OpenAI schema + app-layer Pydantic | OpenAI `strict` mode doesn't support value constraints (min/max length) | research.md RQ-7 |

## Complexity Tracking

No constitution violations requiring justification.

| Concern | Resolution |
|---------|-----------|
| Spec 004 uses OpenAI Chat API, not Agents SDK (Constitution V) | Intentional building block. Spec 005 will layer Agents SDK on top. Validated in Constitution Check above. |
