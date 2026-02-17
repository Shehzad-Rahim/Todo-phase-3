# Tasks: AI Conversation Memory

**Input**: Design documents from `/specs/005-ai-conversation-memory/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/conversations.yaml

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

**Purpose**: Add configuration for conversation memory window and prepare model/schema packages

- [x] T001 Add `conversation_memory_window: int = 10` field to `Settings` class in `backend/app/core/config.py`. This reads from `CONVERSATION_MEMORY_WINDOW` env var with default 10.
- [x] T002 [P] Add `CONVERSATION_MEMORY_WINDOW=10` entry to `backend/.env.example`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Database models, Pydantic schemas, conversation service, and context builder that ALL user stories depend on

**CRITICAL**: No user story work can begin until this phase is complete

- [x] T003 Create Conversation SQLModel in `backend/app/models/conversation.py`: define `Conversation(SQLModel, table=True)` with fields `id: int | None = Field(default=None, primary_key=True)`, `user_id: str = Field(index=True)`, `created_at: datetime = Field(default_factory=datetime.utcnow)`, and relationship `messages: list["Message"] = Relationship(back_populates="conversation", sa_relationship_kwargs={"cascade": "all, delete-orphan", "order_by": "Message.created_at"})` per data-model.md.
- [x] T004 [P] Create Message SQLModel in `backend/app/models/message.py`: define `Message(SQLModel, table=True)` with fields `id: int | None = Field(default=None, primary_key=True)`, `conversation_id: int = Field(foreign_key="conversation.id", index=True)`, `role: str = Field()`, `content: str = Field()`, `created_at: datetime = Field(default_factory=datetime.utcnow)`, and relationship `conversation: Conversation | None = Relationship(back_populates="messages")` per data-model.md.
- [x] T005 Update `backend/app/models/__init__.py` to import and export `Conversation` from `conversation.py` and `Message` from `message.py` alongside existing `Task` export, ensuring both new models are registered with `SQLModel.metadata` for auto-creation on startup.
- [x] T006 Create Pydantic request/response schemas in `backend/app/schemas/conversation.py`: define `SendMessageRequest(BaseModel)` with `message: str = Field(min_length=1, max_length=10000)`, `CreateConversationResponse(BaseModel)` with `conversation_id: int`, `MessageResponse(BaseModel)` with `role: str`, `content: str`, `created_at: datetime`, and `GetConversationResponse(BaseModel)` with `conversation_id: int`, `messages: list[MessageResponse]` per data-model.md and contracts/conversations.yaml.
- [x] T007 Implement conversation service in `backend/app/services/conversation_service.py`: create `ConversationService` class that accepts `session: Session` and `user_id: str` in constructor (matching `TaskService` pattern). Implement methods: `create_conversation() -> Conversation` (creates and returns new conversation with user_id), `get_conversation(conversation_id: int) -> Conversation` (queries by ID, raises 404 HTTPException if not found, raises 403 HTTPException if user_id doesn't match per research.md RQ-4 two-step verification), `add_message(conversation_id: int, role: str, content: str) -> Message` (creates and persists a message in the conversation), `get_recent_messages(conversation_id: int, limit: int) -> list[Message]` (fetches last N messages ordered by created_at ascending for context building), `get_all_messages(conversation_id: int) -> list[Message]` (fetches all messages ordered by created_at ascending for retrieval endpoint). All queries MUST be scoped by user_id per FR-018.
- [x] T008 Implement context builder in `backend/app/services/context_builder.py`: create function `build_conversation_context(conversation_service: ConversationService, conversation_id: int, current_message: str, user_tasks: list[Task], memory_window: int) -> list[dict]` that: (1) calls `build_system_prompt(user_tasks)` from existing `ai_service.py` to get system prompt, (2) calls `conversation_service.get_recent_messages(conversation_id, memory_window)` to get recent history, (3) maps messages to OpenAI format `[{"role": msg.role, "content": msg.content}]`, (4) assembles and returns the complete messages array: `[system_prompt_msg] + history_msgs + [current_user_msg]` per research.md RQ-3. This function MUST NOT call OpenAI — it only builds the context array.
- [x] T009 Modify `interpret_message` in `backend/app/services/ai_service.py`: add an optional parameter `messages: list[dict] | None = None`. When `messages` is provided (not None), use it directly as the `messages` argument to `client.beta.chat.completions.parse()` instead of constructing the default `[system_prompt, user_message]` array. When `messages` is None (default), behavior is identical to Phase 4 — fully backward compatible. This satisfies FR-026 (reuse without duplication) per research.md RQ-2.

**Checkpoint**: Foundation ready — Conversation and Message models registered, schemas defined, conversation service handles all DB operations, context builder assembles multi-turn prompts, AI service accepts pre-built context. Table creation happens automatically on next app startup via existing `create_db_and_tables()` in lifespan handler.

---

## Phase 3: User Story 1 — Start a New Conversation (Priority: P1) MVP

**Goal**: Authenticated user creates a new conversation and receives a conversation ID.

**Independent Test**: `curl -X POST /api/v1/conversations -H "Authorization: Bearer <JWT>"` → returns `{"conversation_id": 1}` and conversation exists in database under authenticated user.

### Implementation for User Story 1

- [x] T010 [US1] Create route handler file `backend/app/api/v1/conversations.py`: define `router = APIRouter(prefix="/conversations", tags=["Conversations"])`. Implement `POST /` endpoint that uses `CurrentUserId` dependency for JWT auth (FR-004), instantiates `ConversationService(session, current_user)`, calls `create_conversation()`, and returns `CreateConversationResponse` with status code 201 per contracts/conversations.yaml.
- [x] T011 [US1] Register conversations router in `backend/app/main.py`: import `conversations.router` from `backend/app/api/v1/conversations.py` and include it with prefix `/api/v1` alongside existing tasks and AI routers.
- [ ] T012 [US1] Verify create conversation flow end-to-end: start the server, authenticate, call `POST /api/v1/conversations`, confirm response is `{"conversation_id": <int>}` with 201 status, confirm conversation record exists in database with correct `user_id` and `created_at`. Verify unauthenticated request returns 401. Verify creating multiple conversations returns unique IDs without affecting existing conversations (US1 Scenarios 1-3).

**Checkpoint**: User Story 1 complete — users can create conversations.

---

## Phase 4: User Story 2 — Send a Message Within a Conversation (Priority: P1)

**Goal**: Authenticated user sends a message in a conversation, system persists both user message and AI reply, returns structured response with optional task action.

**Independent Test**: Create a conversation, then `curl -X POST /api/v1/conversations/1/messages -H "Authorization: Bearer <JWT>" -d '{"message":"Create a task called Buy groceries"}'` → returns `AIActionResponse` with create action, user and assistant messages persisted in DB.

### Implementation for User Story 2

- [x] T013 [US2] Implement `POST /{conversation_id}/messages` endpoint in `backend/app/api/v1/conversations.py`: the handler MUST orchestrate the full pipeline per plan.md Send Message flow: (1) extract JWT via `CurrentUserId`, (2) validate conversation ownership via `ConversationService.get_conversation()` — returns 404/403 as appropriate, (3) validate message body via `SendMessageRequest` Pydantic model (400 for empty/too-long per FR-032/FR-033), (4) persist user message via `conversation_service.add_message(conversation_id, "user", request.message)` BEFORE AI call (FR-005), (5) build context via `build_conversation_context()` using `settings.conversation_memory_window`, (6) call `await interpret_message(message=request.message, user_tasks=user_tasks, messages=context_messages)`, (7) validate via `validate_action()`, (8) execute via `execute_action()`, (9) persist assistant message via `conversation_service.add_message(conversation_id, "assistant", result.reply)` only on success (FR-006), (10) return `AIActionResponse`. Handle all OpenAI errors identically to `backend/app/api/v1/ai.py` (503 for timeout/connection/rate-limit, 500 for parse/unexpected errors per FR-030/FR-034). On AI failure, user message remains persisted but no assistant message is stored (FR-007).
- [ ] T014 [US2] Verify send message flow end-to-end: create a conversation, send "Create a task called Buy groceries", confirm: (a) response matches `AIActionResponse` schema with `action.type = "create"`, (b) user message "Create a task called Buy groceries" exists in message table with `role="user"`, (c) assistant reply exists in message table with `role="assistant"`, (d) task "Buy groceries" created in task table under user. Verify 403 when sending to another user's conversation (US2 Scenario 3). Verify 404 when sending to non-existent conversation (US2 Scenario 4).

**Checkpoint**: User Stories 1 AND 2 complete — users can create conversations and send messages with AI-powered task actions.

---

## Phase 5: User Story 3 — Context-Aware Follow-Up Messages (Priority: P1)

**Goal**: AI uses conversation history to correctly interpret ambiguous follow-up messages like "mark it as done" or "update the first one".

**Independent Test**: Create a conversation, send "Create a task called Prepare presentation", then send "Mark it as done". Verify AI produces a complete action for the correct task using conversation context.

### Implementation for User Story 3

- [ ] T015 [US3] Verify context-aware follow-up flow: create a conversation, send "Create a task called Prepare presentation" (task gets created), then send "Mark it as done" in the same conversation. Confirm: (a) AI receives conversation history including the prior create message and response, (b) AI identifies the previously created task from context, (c) response has `action.type = "complete"` with the correct `task_id` of the "Prepare presentation" task, (d) all 4 messages (2 user + 2 assistant) are persisted in the conversation (US3 Scenario 1).
- [ ] T016 [US3] Verify clarification on ambiguous first message: in a NEW conversation with no history, send "Mark it as done" as the first message. Confirm: (a) AI asks for clarification rather than hallucinating a task reference, (b) response has `action.type = null`, (c) no task operations occur (US3 Scenario 3).
- [ ] T017 [US3] Verify memory window limiting: create a conversation, send more than `CONVERSATION_MEMORY_WINDOW` messages (e.g., 12 messages if window is 10). On the next message, confirm: (a) only the most recent 10 messages are included in the AI context (FR-009), (b) older messages are still persisted in the database and retrievable via GET endpoint, (c) AI response is still valid and contextual within the window (FR-012, SC-007).

**Checkpoint**: All P1 stories (1, 2, 3) complete — users have full conversational AI with context-aware follow-ups.

---

## Phase 6: User Story 5 — User Isolation of Conversations (Priority: P1)

**Goal**: No user can access, view, or send messages to another user's conversations. Isolation is enforced at every endpoint.

**Independent Test**: Create conversations for two different users. Attempt cross-user operations on all three endpoints. All must return 403.

### Implementation for User Story 5

- [ ] T018 [US5] Verify cross-user message send rejection: User A creates conversation C1. User B attempts `POST /api/v1/conversations/C1/messages` with a valid JWT for User B. Confirm: (a) 403 Forbidden returned, (b) no message persisted in C1, (c) no database changes (US5 Scenario 1).
- [ ] T019 [US5] Verify cross-user conversation retrieval rejection: User A creates conversation C1 with messages. User B attempts `GET /api/v1/conversations/C1` with a valid JWT for User B. Confirm: (a) 403 Forbidden returned, (b) no conversation data exposed (US5 Scenario 2).
- [ ] T020 [US5] Verify database query scoping: review all queries in `ConversationService` to confirm that `get_conversation()` uses the two-step verification pattern (query by ID first → 404 if not found, then check user_id → 403 if mismatch) per research.md RQ-4, and that all other queries (`get_recent_messages`, `get_all_messages`) include `user_id` scoping in their conversation ownership check path (FR-018).

**Checkpoint**: All P1 stories complete — create, send message, follow-ups, and user isolation all functional.

---

## Phase 7: User Story 4 — Retrieve Conversation History (Priority: P2)

**Goal**: Authenticated user retrieves the full message history of their conversation in chronological order.

**Independent Test**: Create a conversation, send multiple messages, then `curl -X GET /api/v1/conversations/1 -H "Authorization: Bearer <JWT>"` → returns all messages chronologically with roles, content, and timestamps.

### Implementation for User Story 4

- [x] T021 [US4] Implement `GET /{conversation_id}` endpoint in `backend/app/api/v1/conversations.py`: the handler uses `CurrentUserId` for JWT auth, calls `ConversationService.get_conversation()` for ownership validation (404/403), calls `ConversationService.get_all_messages()` for full history, maps to `GetConversationResponse` with `MessageResponse` objects, and returns 200 per contracts/conversations.yaml. Messages MUST be in chronological order (ascending `created_at`).
- [ ] T022 [US4] Verify retrieve conversation flow: create a conversation, send 3 messages (resulting in 6 total: 3 user + 3 assistant), then retrieve. Confirm: (a) response matches `GetConversationResponse` schema, (b) all 6 messages present in correct chronological order, (c) each message has `role`, `content`, and `created_at` fields, (d) `conversation_id` matches request. Verify 403 for cross-user retrieval (US4 Scenario 2). Verify 404 for non-existent conversation (US4 Scenario 3). Verify empty messages array for new conversation with no messages (US4 Scenario 4).

**Checkpoint**: All user stories complete — create, send, follow-up, retrieve, and isolation all functional.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Edge case handling, error path verification, and backward compatibility confirmation

- [ ] T023 Verify backward compatibility: confirm existing `POST /api/v1/ai/action` endpoint (Phase 4) still works unchanged after all modifications — send a stateless AI action request without any conversation context, verify same behavior as before. The optional `messages` parameter in `interpret_message` must default to `None` and produce identical behavior to Phase 4 when not provided.
- [ ] T024 [P] Verify error edge cases: (a) empty message body returns 400 (FR-032), (b) message > 10,000 chars returns 400 (FR-033), (c) AI service timeout returns 503 with user message still persisted (FR-007, FR-034), (d) AI returns invalid JSON — returns 500, user message persisted, no assistant message stored (FR-030), (e) expired JWT returns 401 on all three endpoints (FR-027).
- [ ] T025 [P] Verify cascade deletion integrity: create a conversation with multiple messages, delete the conversation record directly from database, confirm all associated messages are also deleted via CASCADE constraint (FR-020). Verify that attempting to access the deleted conversation returns 404.
- [ ] T026 Verify server restart resilience: create a conversation, send messages, restart the backend server, retrieve the conversation — confirm all messages are intact and the conversation is fully functional after restart (SC-003, Constitution II stateless server).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 (T001 for config) — BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Phase 2 completion — creates route handler and registers router
- **User Story 2 (Phase 4)**: Depends on Phase 3 (T010 for route handler file, T011 for router registration)
- **User Story 3 (Phase 5)**: Depends on Phase 4 (send message must work before testing follow-ups)
- **User Story 5 (Phase 6)**: Depends on Phase 4 (needs working endpoints to test isolation)
- **User Story 4 (Phase 7)**: Depends on Phase 3 (T010 for route handler file); can run in parallel with Phases 5-6
- **Polish (Phase 8)**: Depends on all user stories being complete

### User Story Dependencies

- **US1 (Create Conversation)**: Foundation only — can start immediately after Phase 2
- **US2 (Send Message)**: Depends on US1 (conversation must exist to send messages)
- **US3 (Follow-Ups)**: Depends on US2 (must be able to send messages to test follow-ups)
- **US5 (User Isolation)**: Depends on US2 (needs working endpoints to test cross-user access)
- **US4 (Retrieve History)**: Depends on US1 (needs route handler file); can be built in parallel with US3/US5

### Within Each User Story

- Models before services (Phase 2 handles this)
- Services before endpoints (Phase 2 handles this)
- Route handler before endpoint-specific verification
- Core flow before edge cases

### Parallel Opportunities

- T001 and T002 (Setup) can run in parallel
- T003 and T004 (Conversation/Message models) can run in parallel
- T018, T019 (isolation tests for different endpoints) can run in parallel
- T024, T025 (error edge cases and cascade deletion) can run in parallel
- US4 (Retrieve History) can run in parallel with US3 (Follow-Ups) and US5 (Isolation) after route handler exists

---

## Parallel Example: Phase 2 Foundation

```bash
# Launch model creation in parallel (different files):
Task: "Create Conversation SQLModel in backend/app/models/conversation.py"
Task: "Create Message SQLModel in backend/app/models/message.py"

# Then sequentially (depends on models):
Task: "Update backend/app/models/__init__.py exports"
Task: "Create Pydantic schemas in backend/app/schemas/conversation.py"

# Launch service layer in parallel (different files, both depend on models):
Task: "Implement conversation service in backend/app/services/conversation_service.py"
Task: "Implement context builder in backend/app/services/context_builder.py"

# Then modify existing service (depends on context builder design):
Task: "Modify interpret_message in backend/app/services/ai_service.py"
```

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

1. Complete Phase 1: Setup (T001-T002)
2. Complete Phase 2: Foundational (T003-T009) — models, schemas, services
3. Complete Phase 3: User Story 1 — Create Conversation (T010-T012)
4. Complete Phase 4: User Story 2 — Send Message (T013-T014)
5. **STOP and VALIDATE**: Create a conversation, send a message, verify task creation works within conversation
6. This delivers the minimal viable conversational AI

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. Add US1 (Create) → Test → MVP conversation creation
3. Add US2 (Send Message) → Test → MVP conversational AI with task actions
4. Add US3 (Follow-Ups) → Test → Context-aware AI (the key differentiator from Phase 4)
5. Add US5 (Isolation) → Test → Security-hardened conversations
6. Add US4 (Retrieve History) → Test → Full conversation experience
7. Polish → Edge cases, backward compat, restart resilience
8. Each story adds value without breaking previous stories

### Key Dependency Chain

```
Setup → Foundation → US1 (Create) → US2 (Send) → US3 (Follow-ups)
                                                 → US5 (Isolation)
                                  → US4 (Retrieve) [parallel with US3/US5]
```

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- The existing Phase 4 `POST /api/v1/ai/action` endpoint MUST remain functional throughout — backward compatibility is mandatory
- All conversation queries MUST be scoped by user_id — no query should ever return data for a user other than the authenticated one
- User messages are ALWAYS persisted before AI call; assistant messages only after successful AI response
