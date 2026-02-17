# Tasks: Semantic Vector Memory

**Input**: Design documents from `/specs/006-semantic-vector-memory/`
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Not explicitly requested in the feature specification. Test tasks are omitted.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Web app**: `backend/app/` for source code
- All paths are relative to repository root

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add pgvector dependency and extend configuration for embedding/semantic memory settings

- [x] T001 Add `pgvector>=0.3.0` to `backend/requirements.txt`
- [x] T002 [P] Add `openai_embedding_model` (default `text-embedding-3-small`) and `semantic_memory_top_k` (default `5`) settings to `backend/app/core/config.py`
- [x] T003 [P] Add `OPENAI_EMBEDDING_MODEL` and `SEMANTIC_MEMORY_TOP_K` entries to `backend/.env.example`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Extend the Message model with the embedding field and enable pgvector at database startup. These MUST be complete before any user story work begins.

**CRITICAL**: No user story work can begin until this phase is complete.

- [x] T004 Enable pgvector extension at database startup — add `CREATE EXTENSION IF NOT EXISTS vector` execution in `backend/app/core/database.py` inside `create_db_and_tables()`, before `SQLModel.metadata.create_all(engine)`. Guard with try/except so startup doesn't fail if pgvector is unavailable.
- [x] T005 Extend Message model with nullable `embedding` field in `backend/app/models/message.py`. Use conditional import: `try: from pgvector.sqlalchemy import Vector; PGVECTOR_AVAILABLE = True except ImportError: PGVECTOR_AVAILABLE = False`. Define `embedding: Any | None = Field(default=None, sa_column=Column(Vector(1536) if PGVECTOR_AVAILABLE else ARRAY(Float), nullable=True))`. Import `Column` from `sqlalchemy`, `ARRAY` and `Float` from `sqlalchemy.dialects.postgresql`.
- [x] T006 Create HNSW index on embedding column — add raw DDL execution `CREATE INDEX IF NOT EXISTS ix_message_embedding_hnsw ON message USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)` in `backend/app/core/database.py` after `create_all()`. Guard with try/except (skip if pgvector unavailable or index already exists).
- [x] T007 Add `update_message_embedding(message_id, embedding)` method to `ConversationService` in `backend/app/services/conversation_service.py`. The method accepts `message_id: int` and `embedding: list[float] | None`, retrieves the Message by ID, sets `message.embedding = embedding`, commits, and refreshes.

**Checkpoint**: Foundation ready — Message model has embedding column, pgvector enabled, ConversationService can store embeddings. User story implementation can now begin.

---

## Phase 3: User Story 1 — Embed User Messages on Send (Priority: P1) MVP

**Goal**: Generate a vector embedding for every user message when it is persisted, store it on the message record, and fall back gracefully if embedding generation fails.

**Independent Test**: Send a message via `POST /api/v1/conversations/{id}/messages`. Query the database directly to confirm the user message has a non-null `embedding` field with 1536 floats. Send another message with the OpenAI API mocked to fail — confirm the message persists with null embedding and the AI response still returns normally.

**Relevant FRs**: FR-001, FR-002, FR-003, FR-004, FR-005, FR-006, FR-007, FR-008, FR-009, FR-010, FR-033

### Implementation for User Story 1

- [x] T008 [P] [US1] Create `EmbeddingService` in `backend/app/services/embedding_service.py`. Class with async method `generate_embedding(text: str) -> list[float] | None`. Reuse the existing `AsyncOpenAI` client from `ai_service.py` (import the module-level `client`). Call `await client.embeddings.create(model=settings.openai_embedding_model, input=text)` and return `response.data[0].embedding`. Catch `APITimeoutError`, `APIConnectionError`, `RateLimitError`, `APIStatusError` — log warning and return `None` on any failure. Export a module-level singleton `embedding_service = EmbeddingService()`.
- [x] T009 [US1] Integrate embedding generation into the send-message pipeline in `backend/app/api/v1/conversations.py`. After step 3 (persist user message) and before step 4 (fetch user tasks): (a) call `embedding = await embedding_service.generate_embedding(request.message)`, (b) call `conversation_service.update_message_embedding(user_message.id, embedding)` to store it. Import `embedding_service` from `services.embedding_service`. Ensure assistant messages (step 10) do NOT get embeddings — no code change needed since only user messages go through this path (FR-003).

**Checkpoint**: User messages now have embeddings stored. Embedding failures result in null embedding with no pipeline disruption. The AI response pipeline still uses Phase 5 context (not yet upgraded). All Phase 4/5 endpoints remain unchanged.

---

## Phase 4: User Story 2 — Semantic Context Retrieval (Priority: P1)

**Goal**: Create the vector repository for similarity search, so the system can find the top-K most relevant past messages for a given query embedding.

**Independent Test**: After US1 is working, send several messages on different topics. Then use the `VectorRepository.search_similar()` method directly (or via the debug endpoint in US5) to verify that a query about "groceries" returns the "Buy groceries" message with a high similarity score.

**Relevant FRs**: FR-011, FR-012, FR-013, FR-014, FR-015, FR-016, FR-027, FR-028

**Dependencies**: Requires Phase 2 (embedding column) and US1 (stored embeddings)

### Implementation for User Story 2

- [x] T010 [US2] Create `VectorRepository` in `backend/app/services/vector_repository.py`. Import `PGVECTOR_AVAILABLE` from `models.message`. Implement `search_similar(session, conversation_id, user_id, query_embedding, exclude_message_id, top_k) -> list[dict]` where each dict has `{"message_id": int, "content": str, "role": str, "created_at": datetime, "similarity": float}`. Two code paths: (1) If `PGVECTOR_AVAILABLE`: execute raw SQL using `<=>` cosine distance operator with JOIN to conversation table filtering by `user_id`, `conversation_id`, `role='user'`, `embedding IS NOT NULL`, `id != exclude_message_id`, `ORDER BY embedding <=> :query_embedding::vector LIMIT :top_k`. Compute similarity as `1 - cosine_distance`. (2) If not `PGVECTOR_AVAILABLE`: query all user messages with non-null embeddings in the conversation (filtered by user_id via JOIN), compute cosine similarity in Python using `math` module, sort descending, return top-K. Wrap entire method in try/except — on any error, log warning and return empty list. Export module-level singleton `vector_repository = VectorRepository()`.

**Checkpoint**: Similarity search works against stored embeddings. User isolation enforced via user_id JOIN filter. Fallback path available for non-pgvector environments. Returns empty list on any error.

---

## Phase 5: User Story 3 — Hybrid Context: Semantic + Recent Window (Priority: P1)

**Goal**: Upgrade the context builder to produce hybrid context that combines semantically retrieved messages with the recent sliding window, deduplicates, and sorts chronologically.

**Independent Test**: In a conversation with 20+ messages on varied topics, send a follow-up referencing an early topic. Verify the AI context includes both the semantically relevant early messages AND the most recent exchanges. The AI should answer correctly about the early topic.

**Relevant FRs**: FR-017, FR-018, FR-019, FR-020, FR-021, FR-022, FR-030, FR-031, FR-032, FR-034

**Dependencies**: Requires US1 (embeddings) and US2 (similarity search)

### Implementation for User Story 3

- [x] T011 [US3] Modify `build_conversation_context()` in `backend/app/services/context_builder.py` to accept two new optional parameters: `semantic_messages: list[dict] | None = None` (results from VectorRepository) and `current_message_content: str | None = None` (for building the current user message dict). Update the function to: (1) Start with system prompt as before. (2) Get recent messages via `conversation_service.get_recent_messages()` as before. (3) If `semantic_messages` is provided and non-empty: merge semantic results with recent messages by message ID deduplication — build a set of IDs from recent messages, add semantic messages whose IDs are not in the set. (4) Sort all merged messages chronologically by `created_at`. (5) Convert to `{"role": ..., "content": ...}` dicts. (6) Append current user message last. If `semantic_messages` is None or empty, behavior is identical to Phase 5 (backward compatible — FR-032).
- [x] T012 [US3] Update the send-message pipeline in `backend/app/api/v1/conversations.py` to use hybrid context. After embedding generation (T009) and before the AI call: (a) if embedding is not None, call `semantic_results = vector_repository.search_similar(session, conversation_id, current_user, embedding, user_message.id, settings.semantic_memory_top_k)`, (b) else `semantic_results = []`. Pass `semantic_messages=semantic_results` to `build_conversation_context()`. Import `vector_repository` from `services.vector_repository`. Wrap similarity search in try/except — on failure, set `semantic_results = []` (fallback to Phase 5 context — FR-034).

**Checkpoint**: The AI now receives hybrid context (semantic + recent window). Old conversations without embeddings fall back to Phase 5 behavior. Embedding or search failures fall back gracefully. All Phase 4/5 endpoints unchanged. SC-001 should be verifiable — AI can answer about early topics in long conversations.

---

## Phase 6: User Story 4 — User Isolation of Semantic Search (Priority: P1)

**Goal**: Verify and ensure that all vector similarity searches are strictly scoped to the authenticated user's conversations.

**Independent Test**: User A creates a conversation with embedded messages. User B sends a message in their own conversation. Verify User A's embeddings never appear in User B's similarity search results.

**Relevant FRs**: FR-027, FR-028, FR-029, FR-036, FR-037

**Dependencies**: Requires US2 (vector repository with user_id filtering)

### Implementation for User Story 4

- [x] T013 [US4] Verify user isolation in `VectorRepository.search_similar()` in `backend/app/services/vector_repository.py` — confirm that both the pgvector SQL query and the fallback Python path include the `JOIN conversation c ON m.conversation_id = c.id WHERE c.user_id = :user_id` filter. This is a verification task — the user_id scoping should already be implemented in T010. If any path is missing the filter, add it. Document the isolation guarantee with a code comment.

**Checkpoint**: User isolation confirmed at the query level for both pgvector and fallback paths. SC-002 met.

---

## Phase 7: User Story 5 — Memory Debug Endpoint (Priority: P3)

**Goal**: Expose a debug endpoint that returns semantic retrieval results (message IDs and similarity scores) for a given query in a conversation.

**Independent Test**: Send several messages in a conversation, then call `GET /api/v1/conversations/{id}/memory/debug?q=groceries`. Verify the response includes `retrieved_message_ids` and `similarity_scores` arrays matching the expected semantic results.

**Relevant FRs**: FR-024, FR-025, FR-026, FR-029, FR-035, FR-036, FR-037, FR-038

**Dependencies**: Requires US2 (vector repository)

**Contract**: `specs/006-semantic-vector-memory/contracts/memory-debug.yaml`

### Implementation for User Story 5

- [x] T014 [P] [US5] Create `MemoryDebugResponse` schema in `backend/app/schemas/memory_debug.py`. Fields: `conversation_id: int`, `query: str`, `retrieved_message_ids: list[int]`, `similarity_scores: list[float]`. Use Pydantic `BaseModel`. Match the contract in `contracts/memory-debug.yaml`.
- [x] T015 [US5] Add `debug_semantic_memory` endpoint to `backend/app/api/v1/conversations.py`. Route: `GET /conversations/{conversation_id}/memory/debug`. Query param: `q: str` (required, min length 1). Auth: `CurrentUserId`. Steps: (1) validate conversation ownership via `conversation_service.get_conversation()` (404/403), (2) generate embedding via `embedding_service.generate_embedding(q)`, (3) if embedding is None, return empty arrays, (4) call `vector_repository.search_similar(session, conversation_id, current_user, embedding, exclude_message_id=0, top_k=settings.semantic_memory_top_k)`, (5) return `MemoryDebugResponse` with `retrieved_message_ids=[r["message_id"] for r in results]` and `similarity_scores=[r["similarity"] for r in results]`.

**Checkpoint**: Debug endpoint operational. Returns correct message IDs and similarity scores. Enforces JWT auth and conversation ownership. SC-007 met.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Backward compatibility verification and final validation

- [x] T016 Verify backward compatibility — confirm Phase 4 `POST /api/v1/ai/action` endpoint works unchanged (FR-030). Confirm Phase 5 `POST /api/v1/conversations`, `GET /api/v1/conversations/{id}`, and `POST /api/v1/conversations/{id}/messages` all work for conversations without embeddings (FR-031, FR-032). Confirm `.env.example` has all new variables documented (FR-006, FR-021).
- [x] T017 [P] Run quickstart.md validation — follow the steps in `specs/006-semantic-vector-memory/quickstart.md` end-to-end: (1) verify pgvector extension, (2) send varied messages, (3) verify embeddings in DB, (4) test debug endpoint, (5) complete architecture verification checklist.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational phase — embedding generation & storage
- **US2 (Phase 4)**: Depends on US1 — needs stored embeddings to search against
- **US3 (Phase 5)**: Depends on US2 — needs similarity search to build hybrid context
- **US4 (Phase 6)**: Depends on US2 — verification of user isolation in vector repository
- **US5 (Phase 7)**: Depends on US2 — debug endpoint uses similarity search
- **Polish (Phase 8)**: Depends on all user stories being complete

### User Story Dependencies

```
Phase 1 (Setup) → Phase 2 (Foundational)
                       │
                       ▼
                  Phase 3 (US1: Embed Messages)
                       │
                       ▼
                  Phase 4 (US2: Semantic Retrieval)
                       │
                  ┌────┼────────┐
                  ▼    ▼        ▼
          Phase 5  Phase 6  Phase 7
          (US3)    (US4)    (US5)
                  │    │        │
                  └────┼────────┘
                       ▼
                  Phase 8 (Polish)
```

### Within Each User Story

- Models/infrastructure before services
- Services before endpoint integration
- Core implementation before error handling verification
- Story complete before moving to dependent stories

### Parallel Opportunities

- **Phase 1**: T002 and T003 can run in parallel (different files)
- **Phase 3 (US1)**: T008 is independent (new file) — can start as soon as Phase 2 completes
- **Phase 4-6**: After US2 completes, US3, US4, and US5 can run in parallel (they touch different files)
- **Phase 7 (US5)**: T014 can run in parallel with T015 setup (schema is a new file)

---

## Parallel Example: After US2 Completes

```bash
# These three can run concurrently after Phase 4 (US2) is done:
Task: T011 [US3] Modify context_builder.py for hybrid context
Task: T013 [US4] Verify user isolation in vector_repository.py
Task: T014 [US5] Create MemoryDebugResponse schema
```

---

## Implementation Strategy

### MVP First (User Stories 1-3)

1. Complete Phase 1: Setup (T001-T003)
2. Complete Phase 2: Foundational (T004-T007)
3. Complete Phase 3: US1 — Embed Messages (T008-T009)
4. Complete Phase 4: US2 — Semantic Retrieval (T010)
5. Complete Phase 5: US3 — Hybrid Context (T011-T012)
6. **STOP and VALIDATE**: The core value proposition is working — AI uses semantic + recent context
7. Continue to US4 (verification) and US5 (debug endpoint)

### Incremental Delivery

1. Setup + Foundational → Embedding column exists, pgvector enabled
2. US1 → Messages get embeddings stored (invisible to user, AI still uses Phase 5 context)
3. US2 → Similarity search works (not yet wired into context)
4. US3 → AI uses hybrid context (visible improvement in long conversations!)
5. US4 → User isolation verified
6. US5 → Debug endpoint available for testing/development
7. Polish → Full validation and backward compatibility confirmed

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- US1 through US3 form a sequential chain (each builds on the previous)
- US4 and US5 can run in parallel after US2
- No test tasks generated (not requested in spec)
- Total latency budget: embedding (~100-200ms) + similarity search (~1-50ms) < 500ms (SC-004)
- Commit after each task or logical group
