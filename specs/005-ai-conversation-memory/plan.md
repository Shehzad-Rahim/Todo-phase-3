# Implementation Plan: AI Conversation Memory

**Branch**: `005-ai-conversation-memory` | **Date**: 2026-02-17 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/005-ai-conversation-memory/spec.md`

## Summary

Add conversation persistence and context-aware AI messaging to the backend. Two new database tables (Conversation, Message) store per-user conversation history. Three new API endpoints (`POST /api/v1/conversations`, `GET /api/v1/conversations/{id}`, `POST /api/v1/conversations/{id}/messages`) manage conversations. A new context builder assembles conversation history into the AI prompt, enabling multi-turn follow-ups. The existing Phase 4 AI pipeline (interpret → validate → execute) is reused without duplication; only the context construction changes from single-message to multi-turn.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI, SQLModel, openai>=1.40.0 (existing), pydantic, pyjwt
**Storage**: Neon Serverless PostgreSQL (existing; two new tables: `conversation`, `message`)
**Testing**: pytest (contract + integration tests)
**Target Platform**: Linux server (containerized)
**Project Type**: Web application (backend only for this spec)
**Performance Goals**: Context retrieval < 50ms; total AI response within 30s (consistent with Spec 004 NFR-002); no more than 2x latency increase over Phase 4
**Constraints**: Stateless server (conversation state reconstructed from DB per request), 30s OpenAI timeout, 10KB message limit, configurable memory window (default 10 messages)
**Scale/Scope**: Single-user personal todo app; conversation history small enough for direct DB queries (no pagination needed for memory window)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Layered Architecture | PASS | Conversation endpoints live in Chat API layer. Repository layer handles DB operations. Context builder feeds AI service. No layer bypass. |
| II. Stateless Server | PASS | Conversation state reconstructed from DB on every request (FR-022). No in-memory session storage, no global variables, no in-process caching. Server is restart-safe. |
| III. Authentication Model | PASS | JWT validated via existing `get_current_user_id` on all endpoints (FR-004). Bearer token only. No cookie auth. |
| IV. MCP Tool Contract Rules | N/A | This spec does not introduce MCP tools. Conversation persistence is a direct DB operation, not a tool. |
| V. Agent Behavior Rules | PARTIAL | Same as Spec 004: uses OpenAI Chat Completions API directly. The context builder adds conversation history to the message array but does not introduce the Agents SDK. This remains a building block. |
| VI. Conversation Engine Rules | PASS | This spec directly implements the conversation engine. On every request: fetch history from DB, append user message, persist user message, run AI, persist AI response, return response, hold no runtime state (Constitution VI enforcement items 1-7). |
| VII. Spec Separation | PASS | Spec 005 defines one boundary: conversation memory and context-aware messaging. Does not overlap Spec 004 (AI action pipeline) — reuses it. |
| VIII. Database Integrity | PASS | Two new SQLModel tables with explicit `user_id` ownership, `created_at` timestamps, foreign key relationships, and cascade deletion. All queries scoped by user. |
| IX. Error Handling | PASS | All error paths return structured JSON (FR-027 through FR-035). No stack traces. Consistent with Spec 004 error patterns. |
| X. NL Command Interpretation | PASS | Same intent mapping as Spec 004. Conversation history provides additional context but does not change the action types or mapping rules. |
| XI. Development Workflow | PASS | Following spec → plan → tasks → implement workflow. |
| XII. Prohibited Practices | PASS | No in-memory state, no hardcoded user IDs, no direct DB writes from AI, spec precedes implementation. |
| XIII. Scalability | PASS | Stateless endpoints, DB-backed state reconstruction, no sticky sessions, restart-safe. Any instance can handle any request. |
| XIV. Determinism | PASS | Context construction is deterministic (FR-011). Same conversation state produces same prompt. Validation identical to Spec 004. |
| XV. Deliverable Structure | PASS | Code goes in `/backend/app/`. Spec in `/specs/005-ai-conversation-memory/`. |

**Constitution V note**: Same rationale as Spec 004. This spec extends the OpenAI Chat Completions integration with multi-turn context. The constitution specifies "OpenAI Agents SDK" for the full Agent Layer (future spec). Spec 005 builds the conversation persistence and context reconstruction that the Agent Layer will consume. No violation; this is the next building block.

## Project Structure

### Documentation (this feature)

```text
specs/005-ai-conversation-memory/
├── plan.md              # This file
├── spec.md              # Feature specification
├── research.md          # Phase 0 research findings
├── data-model.md        # Phase 1 data model
├── quickstart.md        # Phase 1 quickstart guide
├── contracts/
│   └── conversations.yaml  # Phase 1 OpenAPI contract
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
│   │       ├── tasks.py              # Existing (unchanged)
│   │       ├── ai.py                 # Existing (unchanged — Phase 4 stateless endpoint preserved)
│   │       └── conversations.py      # NEW: Conversation route handlers
│   ├── auth/
│   │   ├── __init__.py               # Existing (unchanged)
│   │   └── dependencies.py           # Existing (unchanged)
│   ├── core/
│   │   ├── config.py                 # MODIFIED: add conversation_memory_window setting
│   │   └── database.py               # Existing (unchanged)
│   ├── models/
│   │   ├── __init__.py               # MODIFIED: export Conversation, Message
│   │   ├── task.py                   # Existing (unchanged)
│   │   ├── conversation.py           # NEW: Conversation SQLModel
│   │   └── message.py                # NEW: Message SQLModel
│   ├── schemas/
│   │   ├── ai.py                     # Existing (unchanged)
│   │   └── conversation.py           # NEW: Pydantic schemas for conversation endpoints
│   ├── services/
│   │   ├── __init__.py               # Existing (unchanged)
│   │   ├── task_service.py           # Existing (unchanged)
│   │   ├── ai_service.py             # MODIFIED: accept conversation messages parameter
│   │   ├── ai_validator.py           # Existing (unchanged)
│   │   ├── ai_executor.py            # Existing (unchanged)
│   │   ├── conversation_service.py   # NEW: Conversation repository/service layer
│   │   └── context_builder.py        # NEW: AI context construction with conversation history
│   └── main.py                       # MODIFIED: register conversations router
└── requirements.txt                  # Existing (unchanged — no new dependencies)
```

**Structure Decision**: Web application structure (backend only). All new code goes in the existing `backend/app/` directory following established patterns. Five new files, three modified files. No new dependencies — all required packages already installed.

### File Purposes

| File | Role | Constitution Alignment |
|------|------|----------------------|
| `api/v1/conversations.py` | Route handlers — orchestrate conversation pipeline | FR-025: handlers orchestrate only |
| `models/conversation.py` | Conversation SQLModel — DB table definition | VIII: SQLModel, user_id ownership, timestamps |
| `models/message.py` | Message SQLModel — DB table definition | VIII: SQLModel, foreign key, role, timestamps |
| `schemas/conversation.py` | Pydantic models — API request/response schemas | API contract definitions |
| `services/conversation_service.py` | Conversation repository — all DB operations | FR-023: dedicated repository layer |
| `services/context_builder.py` | Context builder — assembles AI prompt with history | FR-024: dedicated context builder |
| `services/ai_service.py` | AI service — MODIFIED to accept message history | FR-026: reuse existing service |
| `core/config.py` | Settings — MODIFIED: add memory window config | Environment-based configuration |
| `main.py` | App — MODIFIED: register conversations router | Standard FastAPI pattern |

## Request Flows

### Create Conversation

```
POST /api/v1/conversations
        │
        ▼
┌─── Route Handler (conversations.py) ───┐
│  1. Extract JWT → user_id               │
│  2. Call ConversationService.create()    │
│  3. Return { conversation_id }          │
└──────────────────────────────────────────┘
```

### Send Message (core flow)

```
POST /api/v1/conversations/{conversation_id}/messages
        │
        ▼
┌─── Route Handler (conversations.py) ──────────────────────────┐
│  1. Extract JWT → user_id                                      │
│  2. Validate conversation ownership (ConversationService)      │
│  3. Validate message body (length, not empty)                  │
│  4. Persist user message (ConversationService)                 │
│  5. Build AI context (ContextBuilder)                          │
│     ├─ Fetch recent N messages from DB                         │
│     ├─ Fetch user tasks from DB                                │
│     └─ Assemble: system prompt + task context + message history│
│  6. Call AI service with context (interpret_message)           │
│  7. Validate AI response (ai_validator)                        │
│  8. Execute validated action (ai_executor)                     │
│  9. Persist assistant message (ConversationService)            │
│ 10. Return structured response                                 │
└────────────────────────────────────────────────────────────────┘
        │
        ├──(step 5)──▶ Context Builder (context_builder.py)
        │                 ├─ Fetch last N messages from conversation
        │                 ├─ Fetch user tasks via TaskService
        │                 ├─ Build system prompt (reuse build_system_prompt)
        │                 └─ Return messages array for OpenAI
        │
        ├──(step 6)──▶ AI Service (ai_service.py) — MODIFIED
        │                 ├─ Accept pre-built messages array
        │                 ├─ Call OpenAI with full conversation context
        │                 └─ Return parsed AIActionResponse
        │
        ├──(step 7)──▶ Validator (ai_validator.py) — UNCHANGED
        │                 └─ Same validation as Phase 4
        │
        └──(step 8)──▶ Executor (ai_executor.py) — UNCHANGED
                          └─ Same execution as Phase 4
```

### Retrieve Conversation

```
GET /api/v1/conversations/{conversation_id}
        │
        ▼
┌─── Route Handler (conversations.py) ───┐
│  1. Extract JWT → user_id               │
│  2. Validate conversation ownership      │
│  3. Fetch all messages (ordered)         │
│  4. Return { conversation_id, messages } │
└──────────────────────────────────────────┘
```

## Key Technical Decisions

| Decision | Choice | Rationale | Reference |
|----------|--------|-----------|-----------|
| Conversation ID type | Auto-incrementing integer | Simple, sequential, URL-friendly. Consistent with spec requirement for `number` type. No need for UUIDs (conversations aren't cross-system identifiers). | spec FR-001 |
| Message ID type | Auto-incrementing integer | Messages are internal to conversations; no external reference needed. Efficient for ordering queries. | spec FR-008 |
| Memory window | Configurable via `CONVERSATION_MEMORY_WINDOW` env var, default 10 | Prevents token overflow. 10 messages (~5 turns) balances context retention with token budget. | spec FR-009, FR-012 |
| AI service modification | Add optional `messages` parameter to `interpret_message` | Minimal change: when `messages` is provided, use it directly instead of building single-message array. Backward compatible with Phase 4's stateless endpoint. | FR-026: reuse without duplication |
| Context builder separation | Dedicated `context_builder.py` module | Keeps context assembly logic separate from AI communication. Single responsibility. Testable independently. | FR-024 |
| User message persistence timing | Persist before AI call | Ensures user message is never lost even if AI call fails (FR-005, FR-007). |  spec FR-005 |
| Assistant message persistence timing | Persist after successful AI response only | Malformed/failed AI responses are not persisted (edge case from spec). | spec FR-006 |
| Cascade deletion | SQLModel/SQLAlchemy `cascade="all, delete-orphan"` | Database-level enforcement of FK integrity for message cleanup. | spec FR-020 |
| Conversation ownership check | Single query: `SELECT ... WHERE id=? AND user_id=?` | Atomic ownership verification prevents TOCTOU race conditions. Returns 404 for non-existent, 403 for wrong owner (disambiguated by separate existence check). | spec FR-016 |

## Complexity Tracking

No constitution violations requiring justification.

| Concern | Resolution |
|---------|-----------|
| Spec 005 uses OpenAI Chat API, not Agents SDK (Constitution V) | Same rationale as Spec 004. Building block approach — conversation persistence and context reconstruction are prerequisites for the Agent Layer. |
| Repository pattern for conversations (could be simpler direct queries) | Justified by FR-023 mandate and constitution I (layered architecture). Repository centralizes all conversation DB operations, prevents query logic leaking into route handlers. |
