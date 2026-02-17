# Tasks: AI-Powered Task Actions

**Input**: Design documents from `/specs/004-ai-task-actions/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/ai-action.yaml

**Tests**: Not explicitly requested in spec. Test tasks omitted.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2)
- Includes exact file paths in descriptions

## Path Conventions

- **Web app (backend only)**: `backend/app/` for source, `backend/tests/` for tests
- Follows existing project structure from plan.md

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the `openai` dependency and configure environment variables

- [x] T001 Add `openai>=1.40.0` to `backend/requirements.txt`
- [x] T002 Add `openai_api_key: str` and `openai_model: str = "gpt-4o"` fields to Settings class in `backend/app/core/config.py`
- [x] T003 [P] Create `backend/app/schemas/` package with `__init__.py` in `backend/app/schemas/__init__.py`
- [x] T004 [P] Add `OPENAI_API_KEY` and `OPENAI_MODEL` entries to `backend/.env.example`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Pydantic schemas and the three service-layer modules that ALL user stories depend on

**CRITICAL**: No user story work can begin until this phase is complete

- [x] T005 Define Pydantic schemas (`AIActionRequest`, `AIActionResponse`, `Action`, `ActionPayload`) in `backend/app/schemas/ai.py` per data-model.md. `AIActionResponse` MUST work as both the OpenAI `response_format` and the API response body. All optional fields MUST use `Optional[T]` (nullable) for OpenAI Structured Outputs compatibility. `AIActionRequest.message` MUST have `min_length=1, max_length=10000` validation.
- [x] T006 Implement AI service in `backend/app/services/ai_service.py`: create module-level `AsyncOpenAI` singleton with 30s timeout and `max_retries=0`; implement `build_system_prompt(tasks: list[Task]) -> str` that defines assistant role, action rules, and injects user tasks as context (FR-019 through FR-024); implement `async def interpret_message(message: str, user_tasks: list[Task]) -> AIActionResponse` that calls `client.beta.chat.completions.parse()` with `response_format=AIActionResponse` and handles refusal/None/API errors per research.md error layers.
- [x] T007 Implement validation layer in `backend/app/services/ai_validator.py`: implement `validate_action(action_response: AIActionResponse, session: Session, user_id: str) -> AIActionResponse | HTTPException` that checks type/payload null consistency (FR-006), title length 1-255 chars for create/update (FR-017), task_id existence in DB for update/complete (FR-013), task_id ownership for update/complete (FR-014/FR-015), and update has at least one change field (FR-008).
- [x] T008 Implement executor layer in `backend/app/services/ai_executor.py`: implement `execute_action(action_response: AIActionResponse, session: Session, user_id: str) -> AIActionResponse` that dispatches to `TaskService.create_task()` for create, `TaskService.update_task()` for update, `TaskService.toggle_complete()` for complete, and returns the response unmodified for null actions. Use existing `TaskService(session, user_id)` pattern.
- [x] T009 Update `backend/app/services/__init__.py` to export `ai_service`, `ai_validator`, `ai_executor` modules.
- [x] T010 Create route handler in `backend/app/api/v1/ai.py`: define `router = APIRouter(prefix="/ai", tags=["AI Actions"])`; implement `POST /action` endpoint that uses `CurrentUserId` dependency for JWT auth (FR-011), validates message length, calls AI service `interpret_message`, calls validator `validate_action`, calls executor `execute_action`, and returns `AIActionResponse`. Route handler MUST only orchestrate (FR-028); all logic in service layers. Handle all error types: `openai.APITimeoutError` → 503, `openai.APIConnectionError` → 503, `openai.RateLimitError` → 503, `openai.APIStatusError` → 503, unexpected → 500 (FR-029 through FR-035).
- [x] T011 Register AI router in `backend/app/main.py`: import `ai.router` from `backend/app/api/v1/ai.py` and include it with prefix `/api/v1` alongside existing tasks router.

**Checkpoint**: Foundation ready — the full pipeline (route → AI service → validator → executor) is wired up. User story verification can begin.

---

## Phase 3: User Story 1 — Create Task via Natural Language (Priority: P1) MVP

**Goal**: Authenticated user sends a natural language message, AI interprets create intent, backend validates and creates the task.

**Independent Test**: `curl -X POST /api/v1/ai/action -H "Authorization: Bearer <JWT>" -d '{"message":"Create a task to finish the report tomorrow"}'` → task created in DB, confirmation reply returned.

### Implementation for User Story 1

- [x] T012 [US1] Verify create flow end-to-end: ensure `ai_service.build_system_prompt` includes instruction for create action mapping (FR-019, FR-022), ensure `ai_validator.validate_action` passes create payloads with valid title (1-255 chars) and rejects titles exceeding 255 chars (FR-017), ensure `ai_executor.execute_action` calls `TaskService.create_task(title)` and returns response with created task confirmation.
- [x] T013 [US1] Verify that when AI returns `action.type = null` for ambiguous create requests (e.g., "Create a task" with no title), no database change occurs and a clarification reply is returned (FR-006, US1 Scenario 4).
- [x] T014 [US1] Verify error handling: missing JWT returns 401 (FR-029), message exceeding 10,000 chars returns 400 (FR-018), AI service timeout returns 503 (FR-034).

**Checkpoint**: User Story 1 complete — users can create tasks via natural language.

---

## Phase 4: User Story 2 — Complete Task via Natural Language (Priority: P1)

**Goal**: Authenticated user asks to mark a task as done. AI identifies the task from injected context, backend validates ownership and marks it complete.

**Independent Test**: Create a task, then `curl -X POST /api/v1/ai/action -H "Authorization: Bearer <JWT>" -d '{"message":"Mark task <UUID> as done"}'` → task completion status changes in DB.

### Implementation for User Story 2

- [x] T015 [US2] Verify complete flow end-to-end: ensure system prompt includes user's task list with IDs (FR-023), ensure AI can map "Mark task X as done" to `action.type = "complete"` with correct `task_id` in payload (FR-009), ensure validator checks task_id exists (FR-013) and belongs to user (FR-014), ensure executor calls `TaskService.toggle_complete(task_id)`.
- [x] T016 [US2] Verify cross-user rejection: when AI produces a task_id belonging to another user, validator returns 403 Forbidden (FR-015, US2 Scenario 2).
- [x] T017 [US2] Verify non-existent task rejection: when AI produces a task_id that does not exist, validator returns 404 Not Found (FR-031, US2 Scenario 3).

**Checkpoint**: User Stories 1 AND 2 complete — users can create and complete tasks via natural language.

---

## Phase 5: User Story 5 — Validation Rejects Invalid AI Output (Priority: P1)

**Goal**: Backend validation layer catches all categories of invalid AI output without database corruption.

**Independent Test**: Simulate malformed AI responses and verify safe error responses with no DB changes.

### Implementation for User Story 5

- [x] T018 [US5] Verify malformed JSON handling: when OpenAI returns `parsed = None` or refusal, the route handler returns a safe 500 error with user-friendly message and no stack traces (FR-030, NFR-003).
- [x] T019 [US5] Verify unsupported action type handling: if somehow an invalid action type bypasses OpenAI schema, validator catches and returns 400 (FR-033, US5 Scenario 4).
- [x] T020 [US5] Verify type/payload consistency: when `action.type` is non-null but `action.payload` is null (or vice versa), validator rejects with 400 (FR-006).
- [x] T021 [US5] Verify all error responses are structured JSON with `detail` field, no stack traces, no API keys exposed (FR-035, NFR-003).

**Checkpoint**: All P1 stories complete — create, complete, and validation are fully functional.

---

## Phase 6: User Story 3 — Update Task via Natural Language (Priority: P2)

**Goal**: Authenticated user asks to rename or update a task. AI identifies the task, backend validates and applies the update.

**Independent Test**: Create a task, then `curl -X POST /api/v1/ai/action -H "Authorization: Bearer <JWT>" -d '{"message":"Rename task <UUID> to Submit invoice"}'` → task title updated in DB.

### Implementation for User Story 3

- [x] T022 [US3] Verify update flow end-to-end: ensure system prompt includes update action rules (FR-022), ensure AI maps "Rename task X to Y" to `action.type = "update"` with `task_id` and `title` in payload (FR-008), ensure validator checks task_id exists and belongs to user, and that at least one of title or description is provided, ensure executor calls `TaskService.update_task(task_id, title)`.
- [x] T023 [US3] Verify cross-user and non-existent task rejection for update actions: same validation as complete (FR-015, FR-031, US3 Scenarios 3-4).

**Checkpoint**: User Stories 1, 2, 3, AND 5 complete — create, complete, update, and validation all functional.

---

## Phase 7: User Story 4 — Conversational Response Without Action (Priority: P2)

**Goal**: Non-actionable messages return conversational replies without triggering any database mutation.

**Independent Test**: `curl -X POST /api/v1/ai/action -H "Authorization: Bearer <JWT>" -d '{"message":"Hello, how are you?"}'` → reply returned with `action.type = null`, no DB changes.

### Implementation for User Story 4

- [x] T024 [US4] Verify conversational flow: send non-actionable messages ("Hello", "What tasks do I have?"), confirm response has `action.type = null` and `action.payload = null`, confirm no database writes occur (FR-006, US4 Scenarios 1-2).
- [x] T025 [US4] Verify ambiguity handling: send ambiguous message like "task 5", confirm AI asks for clarification rather than guessing an action (US4 Scenario 3, Constitution X — ambiguous requests trigger clarification).

**Checkpoint**: All user stories complete — full AI task action pipeline is operational.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Edge cases, hardening, and final validation

- [x] T026 [P] Verify edge case: message with exactly 10,000 characters is accepted; 10,001 characters returns 400 (FR-018)
- [x] T027 [P] Verify edge case: task title at exactly 255 characters is accepted; 256 characters from AI is rejected by validator (FR-017)
- [x] T028 [P] Verify that `OPENAI_API_KEY` missing from environment causes a fail-fast startup error, not a runtime crash
- [x] T029 Run quickstart.md validation: execute all curl commands from `specs/004-ai-task-actions/quickstart.md` and verify expected responses

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 completion — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Phase 2 — first story to verify pipeline works
- **US2 (Phase 4)**: Depends on Phase 2 — can run in parallel with US1
- **US5 (Phase 5)**: Depends on Phase 2 — can run in parallel with US1/US2
- **US3 (Phase 6)**: Depends on Phase 2 — can run in parallel with P1 stories
- **US4 (Phase 7)**: Depends on Phase 2 — can run in parallel with other stories
- **Polish (Phase 8)**: Depends on all user stories being complete

### User Story Dependencies

- **US1 (Create — P1)**: No dependencies on other stories. MVP scope.
- **US2 (Complete — P1)**: No dependencies on other stories. Requires tasks to exist (can create manually via existing CRUD).
- **US5 (Validation — P1)**: No dependencies on other stories. Tests validation layer independently.
- **US3 (Update — P2)**: No dependencies on other stories. Requires tasks to exist.
- **US4 (Conversational — P2)**: No dependencies on other stories. Tests null-action path.

### Within Each User Story

- Foundational service layers (Phase 2) MUST be complete first
- Verification tasks test the pipeline for that specific action type
- Each story is independently testable after Phase 2

### Parallel Opportunities

Within Phase 1:
- T003 and T004 can run in parallel (different files)

Within Phase 2:
- T005 must complete before T006, T007, T008 (they depend on schemas)
- T006, T007, T008 can run in parallel after T005 (different service files)
- T009 depends on T006, T007, T008
- T010 depends on T005, T006, T007, T008 (needs schemas + services)
- T011 depends on T010 (needs router to register)

After Phase 2:
- All user story phases (3-7) can run in parallel
- Within Phase 8: T026, T027, T028 can run in parallel

---

## Parallel Example: Phase 2 (Foundational)

```bash
# Sequential: schemas first
T005  # Define Pydantic schemas (AIActionRequest, AIActionResponse, Action, ActionPayload)

# Parallel: three service layers (different files, depend only on T005)
T006  # AI service (ai_service.py) — builds prompt, calls OpenAI
T007  # Validator (ai_validator.py) — schema + ownership validation
T008  # Executor (ai_executor.py) — dispatches to TaskService

# Sequential: exports + route handler + registration
T009  # Update services __init__.py
T010  # Create route handler (ai.py) — orchestrates pipeline
T011  # Register router in main.py
```

## Parallel Example: User Stories After Phase 2

```bash
# All user stories can proceed in parallel after Phase 2
# Recommended order (sequential, single developer):
Phase 3 (US1: Create)    # MVP — verify pipeline works end-to-end
Phase 4 (US2: Complete)   # Second P1 — extends pipeline to complete action
Phase 5 (US5: Validation) # Third P1 — hardens pipeline safety
Phase 6 (US3: Update)     # P2 — adds update action
Phase 7 (US4: Converse)   # P2 — verifies null-action path

# Or in parallel (multiple developers):
Developer A: Phase 3 (US1) → Phase 6 (US3)
Developer B: Phase 4 (US2) → Phase 7 (US4)
Developer C: Phase 5 (US5) → Phase 8 (Polish)
```

---

## Implementation Strategy

### MVP Scope

**User Story 1 (Create Task via NL)** is the MVP. After Phase 2 + Phase 3:
- The full pipeline is wired: route → AI → validator → executor
- Users can create tasks via natural language
- All error handling is in place
- All other stories extend this same pipeline

### Incremental Delivery

1. **Phase 1-2**: Infrastructure + full pipeline (7 new/modified files)
2. **Phase 3**: MVP — create works end-to-end
3. **Phase 4**: Complete works end-to-end
4. **Phase 5**: Validation hardened, all P1 stories done
5. **Phase 6-7**: P2 stories (update + conversational)
6. **Phase 8**: Edge cases and quickstart validation

### Files Modified/Created

| File | Action | Phase |
|------|--------|-------|
| `backend/requirements.txt` | MODIFIED | 1 |
| `backend/app/core/config.py` | MODIFIED | 1 |
| `backend/.env.example` | MODIFIED | 1 |
| `backend/app/schemas/__init__.py` | NEW | 1 |
| `backend/app/schemas/ai.py` | NEW | 2 |
| `backend/app/services/ai_service.py` | NEW | 2 |
| `backend/app/services/ai_validator.py` | NEW | 2 |
| `backend/app/services/ai_executor.py` | NEW | 2 |
| `backend/app/services/__init__.py` | MODIFIED | 2 |
| `backend/app/api/v1/ai.py` | NEW | 2 |
| `backend/app/main.py` | MODIFIED | 2 |

**Total**: 5 new files, 6 modified files
