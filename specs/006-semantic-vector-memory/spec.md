# Feature Specification: Semantic Vector Memory

**Feature Branch**: `006-semantic-vector-memory`
**Created**: 2026-02-17
**Status**: Draft
**Input**: Phase 6 upgrades conversational memory from simple recent-message retrieval to semantic memory using vector embeddings, enabling the AI assistant to retrieve contextually relevant past messages via similarity search.

## Problem Statement

In Phase 5, the AI assistant retrieves only the most recent N messages (a sliding window) for conversation context. This approach fails when users reference topics from earlier in long conversations — the relevant context has already "scrolled out" of the window. Phase 6 introduces semantic vector memory: user messages are embedded and stored, enabling similarity-based retrieval of the most relevant past messages regardless of their position in the conversation. This dramatically improves follow-up accuracy in long-running conversations while preventing token overflow.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Embed User Messages on Send (Priority: P1)

When an authenticated user sends a message in a conversation, the system generates a vector embedding of that message and stores it alongside the message record. This happens transparently as part of the existing send-message pipeline.

**Why this priority**: Embedding storage is the foundational capability. Without stored embeddings, no semantic retrieval is possible. This must work before any retrieval story can be tested.

**Independent Test**: Send a message in a conversation, then query the database directly to confirm an embedding vector is stored on the message record. Verify the embedding is non-null and has the expected dimensionality.

**Acceptance Scenarios**:

1. **Given** an authenticated user with an existing conversation, **When** they send a message, **Then** the user message is persisted with a non-null embedding vector in the database.
2. **Given** an authenticated user sends a message, **When** embedding generation succeeds, **Then** the AI response pipeline continues normally and the structured response is returned.
3. **Given** an authenticated user sends a message, **When** embedding generation fails (OpenAI error), **Then** the message is persisted with a null embedding, the AI response pipeline still completes using fallback context (recent-window), and the response is returned normally.
4. **Given** an assistant message is persisted after AI response, **When** the message has role "assistant", **Then** no embedding is generated (embeddings are only for user messages).

---

### User Story 2 - Semantic Context Retrieval for AI Responses (Priority: P1)

When the AI processes a user message in a conversation, the system generates an embedding for the current query, performs similarity search against past user messages in that conversation, and injects the top-K most relevant messages into the AI context alongside the system prompt and current tasks.

**Why this priority**: This is the core value proposition of Phase 6. It enables the AI to reference contextually relevant past messages rather than just the most recent ones, dramatically improving follow-up accuracy in long conversations.

**Independent Test**: Create a conversation, send 15+ messages on varied topics, then send a follow-up referencing an early topic. Verify the AI receives relevant early messages in its context and produces a correct response.

**Acceptance Scenarios**:

1. **Given** a conversation with 20+ messages on mixed topics, **When** the user sends a follow-up referencing an early topic, **Then** the system retrieves semantically relevant early messages and the AI responds accurately using that context.
2. **Given** a conversation with embedded messages, **When** the system builds AI context, **Then** the context includes: system prompt + current tasks + top-K semantically relevant messages + current user message.
3. **Given** a conversation where some messages have null embeddings (from embedding failures), **When** similarity search runs, **Then** messages with null embeddings are excluded from results and the system falls back gracefully.
4. **Given** a conversation with fewer messages than K, **When** similarity search runs, **Then** all available embedded messages are returned (no error for under-K results).

---

### User Story 3 - Hybrid Context: Semantic + Recent Window (Priority: P1)

The context builder combines semantically retrieved messages with the most recent messages to ensure the AI has both topical relevance and conversational continuity.

**Why this priority**: Pure semantic retrieval may miss the most recent exchanges that provide conversational flow. A hybrid approach (semantic + recent window) gives the AI both relevant historical context and immediate conversational continuity.

**Independent Test**: In a long conversation, send a follow-up referencing an old topic while the recent messages discuss a different topic. Verify the AI context contains both the semantically relevant old messages and the most recent exchanges.

**Acceptance Scenarios**:

1. **Given** a conversation with 30+ messages, **When** context is built, **Then** the context includes both top-K semantically relevant messages AND the most recent M messages from the sliding window.
2. **Given** a message appears in both the semantic results and the recent window, **When** context is assembled, **Then** the message appears only once (deduplication).
3. **Given** context construction, **When** injecting messages, **Then** all context messages are ordered chronologically by their original `created_at` timestamp, regardless of how they were retrieved.

---

### User Story 4 - User Isolation of Semantic Search (Priority: P1)

All vector similarity searches are strictly scoped to the authenticated user's conversations. No embedding data from other users is ever accessible, even indirectly through similarity queries.

**Why this priority**: Security is non-negotiable. Semantic search introduces a new data access path that must be locked down identically to direct database queries.

**Independent Test**: User A creates a conversation with embedded messages. User B performs a similarity search (via sending a message in their own conversation). Verify User A's embeddings never appear in User B's results.

**Acceptance Scenarios**:

1. **Given** User A has embedded messages in conversation C1, **When** User B sends a message in their own conversation, **Then** similarity search does not return any of User A's messages.
2. **Given** an authenticated user, **When** similarity search executes, **Then** the query includes a `user_id` filter ensuring only the authenticated user's messages are searched.
3. **Given** the debug endpoint, **When** User B requests debug info for User A's conversation, **Then** the system returns 403 Forbidden.

---

### User Story 5 - Memory Debug Endpoint (Priority: P3)

An authenticated user (or developer during testing) can retrieve debug information about which messages were semantically retrieved and their similarity scores for a given query in a conversation.

**Why this priority**: This is a development/debugging aid, not a core user feature. It enables verification of semantic retrieval quality during development and testing but is not required for the AI assistant to function.

**Independent Test**: Send a message in a conversation, then call the debug endpoint with the same message text. Verify the response includes retrieved message IDs and similarity scores.

**Acceptance Scenarios**:

1. **Given** an authenticated user owns conversation C1, **When** they call `GET /api/v1/conversations/{id}/memory/debug?q=<query>`, **Then** the response includes `retrieved_message_ids` and `similarity_scores` arrays.
2. **Given** an authenticated user, **When** they call the debug endpoint for a conversation they don't own, **Then** the system returns 403 Forbidden.
3. **Given** an authenticated user, **When** they call the debug endpoint for a non-existent conversation, **Then** the system returns 404 Not Found.
4. **Given** a conversation with no embedded messages, **When** the debug endpoint is called, **Then** empty arrays are returned.

---

### Edge Cases

- What happens when the embedding API is unavailable? The message is persisted with a null embedding. The AI response pipeline falls back to the Phase 5 recent-window context builder. No error is surfaced to the user.
- What happens when a conversation has no embedded messages? The semantic retrieval returns empty results, and context falls back entirely to the recent-window approach from Phase 5.
- What happens when top-K returns fewer than K results? The system uses whatever results are available. No padding or error.
- What happens when the same message is both semantically relevant and in the recent window? Deduplication ensures it appears only once in the context.
- What happens when embeddings have different dimensionality (model upgrade)? The system MUST use a single, consistent embedding model. If the model changes, existing embeddings become incompatible and must be regenerated (out of scope for this spec).
- What happens when a conversation is deleted? Cascade deletion removes all messages and their embeddings. No orphaned vectors remain.
- What happens when a user sends an extremely short message (e.g., "yes")? The system still generates an embedding. Short messages may have low similarity scores, which is acceptable.
- What happens when embedding + AI call combined exceed timeout? The endpoint should handle embedding failures gracefully (null embedding) and proceed with the AI call independently.

## Requirements *(mandatory)*

### Functional Requirements

**Embedding Generation**
- **FR-001**: System MUST generate a vector embedding for every user message (role="user") when it is persisted in a conversation.
- **FR-002**: System MUST use the OpenAI Embeddings API (server-side only) with model `text-embedding-3-small` for embedding generation.
- **FR-003**: Embeddings MUST NOT be generated for assistant messages (role="assistant").
- **FR-004**: If embedding generation fails (API error, timeout), the message MUST still be persisted with a null embedding field, and the AI response pipeline MUST continue using fallback context.
- **FR-005**: Embeddings MUST be stored once per message and reused; no re-computation on retrieval.
- **FR-006**: The embedding model name MUST be configurable via environment variable with default `text-embedding-3-small`.

**Embedding Storage**
- **FR-007**: The Message model MUST be extended with a nullable `embedding` field capable of storing float vectors.
- **FR-008**: If pgvector extension is available in the database, the embedding field SHOULD use the `vector` column type for optimized similarity search.
- **FR-009**: If pgvector is not available, the embedding field MUST use a JSON/float-array column type as a fallback.
- **FR-010**: The embedding dimensionality MUST match the output of the configured embedding model (1536 dimensions for `text-embedding-3-small`).

**Semantic Retrieval**
- **FR-011**: When building AI context, the system MUST generate an embedding for the current user query and perform similarity search against past user messages in the conversation.
- **FR-012**: Similarity search MUST use cosine similarity (or equivalent distance metric supported by the storage backend).
- **FR-013**: Similarity search MUST return the top-K most similar messages, where K is configurable via environment variable with default 5.
- **FR-014**: Similarity search MUST exclude the current message being sent (only search against past messages).
- **FR-015**: Similarity search MUST exclude messages with null embeddings.
- **FR-016**: Similarity search results MUST be scoped to the authenticated user's conversation(s) only.

**Context Construction**
- **FR-017**: The context builder MUST produce a hybrid context combining: (1) system prompt, (2) user's current tasks, (3) top-K semantically relevant past messages, (4) recent M messages from sliding window (Phase 5), (5) current user message.
- **FR-018**: When a message appears in both the semantic results and the recent window, it MUST appear only once in the final context (deduplication).
- **FR-019**: All context messages MUST be ordered chronologically by their original `created_at` timestamp.
- **FR-020**: The recent message window (M) from Phase 5 MUST continue to be configurable via `CONVERSATION_MEMORY_WINDOW` (default 10).
- **FR-021**: The semantic retrieval count (K) MUST be configurable via `SEMANTIC_MEMORY_TOP_K` environment variable (default 5).

**API Changes**
- **FR-022**: The existing `POST /api/v1/conversations/{conversation_id}/messages` endpoint MUST continue to function with no breaking changes to its request/response contract.
- **FR-023**: The existing `POST /api/v1/conversations` and `GET /api/v1/conversations/{conversation_id}` endpoints MUST remain unchanged.
- **FR-024**: System SHOULD expose a `GET /api/v1/conversations/{conversation_id}/memory/debug` endpoint that returns retrieved message IDs and similarity scores for a given query.
- **FR-025**: The debug endpoint MUST accept a query parameter `q` (the query text to search against).
- **FR-026**: The debug endpoint MUST require JWT authentication and conversation ownership validation.

**Authorization & Isolation**
- **FR-027**: All similarity search queries MUST filter by the authenticated user's `user_id`.
- **FR-028**: Cross-user embedding access or similarity search MUST be impossible at the query level.
- **FR-029**: The debug endpoint MUST enforce the same ownership rules as all other conversation endpoints (403 for cross-user, 404 for missing).

**Backward Compatibility**
- **FR-030**: The Phase 4 stateless `POST /api/v1/ai/action` endpoint MUST continue to work unchanged.
- **FR-031**: The Phase 5 conversation endpoints MUST continue to function; semantic retrieval enhances but does not replace the existing pipeline.
- **FR-032**: If no embeddings exist in a conversation (e.g., older conversations created before Phase 6), the system MUST fall back to the Phase 5 recent-window context builder transparently.

**Error Handling**
- **FR-033**: Embedding API timeout or connection error MUST NOT cause the message send pipeline to fail — the message is persisted with null embedding and the pipeline continues.
- **FR-034**: Similarity search errors MUST NOT cause the message send pipeline to fail — the system falls back to Phase 5 recent-window context.
- **FR-035**: Missing or invalid JWT MUST return 401 Unauthorized on all endpoints including debug.
- **FR-036**: Conversation ownership mismatch MUST return 403 Forbidden.
- **FR-037**: Non-existent conversation MUST return 404 Not Found.
- **FR-038**: All error responses MUST be structured JSON with consistent format (no stack traces).

### Key Entities

- **Message** (extended from Phase 5): A single exchange unit within a conversation. Extended with a nullable `embedding` field (float vector) that stores the semantic embedding for user messages. Assistant messages have null embeddings.
- **Conversation** (unchanged from Phase 5): A container for messages between one user and the AI. No schema changes.
- **Task** (unchanged from Phase 2): Referenced by AI actions. No schema changes.
- **AI Action Response** (unchanged from Phase 4): The structured reply format. No schema changes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a conversation with 50+ messages, a follow-up referencing a topic from the first 10 messages results in the AI correctly using that early context — demonstrating semantic retrieval beyond the sliding window.
- **SC-002**: 100% of similarity searches are scoped by `user_id`; no cross-user embedding data is ever returned.
- **SC-003**: When embedding generation fails, the message send pipeline completes successfully using fallback context with no user-visible error.
- **SC-004**: The message send latency increases by no more than 500ms compared to Phase 5 (accounting for embedding generation and similarity search).
- **SC-005**: All Phase 4 and Phase 5 endpoints continue to function identically; zero regressions.
- **SC-006**: Context deduplication ensures no message appears twice in the AI prompt, even when the same message is retrieved by both semantic search and the recent window.
- **SC-007**: The debug endpoint returns correct message IDs and similarity scores matching the actual retrieval used for AI context.
- **SC-008**: Conversations created before Phase 6 (without embeddings) continue to work using Phase 5 recent-window fallback.

## Scope

### In Scope

- Embedding generation for user messages via OpenAI Embeddings API
- Nullable `embedding` field on Message model (vector or float-array storage)
- Embedding service layer for generating and storing embeddings
- Vector repository layer for similarity search queries
- Semantic context builder (hybrid: semantic retrieval + recent window + deduplication)
- Configurable top-K retrieval via `SEMANTIC_MEMORY_TOP_K` environment variable
- Configurable embedding model via `OPENAI_EMBEDDING_MODEL` environment variable
- Optional debug endpoint `GET /api/v1/conversations/{conversation_id}/memory/debug`
- Graceful fallback when embeddings are unavailable
- User isolation on all vector search operations
- pgvector support (preferred) with float-array fallback

### Out of Scope

- Cross-user semantic search or shared memory
- Cross-conversation semantic search (search is scoped to single conversation)
- External vector databases (Pinecone, Weaviate, etc.)
- Real-time streaming or WebSocket delivery
- Background workers for batch embedding generation
- Autonomous summarization or memory compression
- Re-embedding existing messages (migration of pre-Phase 6 messages)
- Frontend UI changes for semantic memory
- Embedding-based task search (embeddings are for conversation messages only)
- Delete task via AI (consistent with prior spec scopes)

## Assumptions

- Authentication system from Spec 001 is fully operational.
- Task CRUD API from Spec 002 is fully operational.
- AI task actions from Spec 004 are fully operational.
- Conversation memory from Spec 005 is fully operational.
- Neon PostgreSQL supports the pgvector extension (or float-array fallback is acceptable).
- OpenAI Embeddings API (`text-embedding-3-small`) returns 1536-dimensional vectors.
- The embedding API call adds ~100-300ms latency per request, acceptable within the 500ms budget.
- Embedding storage per message is ~6KB (1536 floats x 4 bytes), acceptable for the expected conversation volumes.
- SQLModel can accommodate the embedding field extension (via SQLAlchemy Column override if needed).

## Dependencies

- **Spec 001** (Cross-Service Authentication): JWT validation, `get_current_user_id` utility.
- **Spec 002** (Task CRUD API): Task model, database operations.
- **Spec 004** (AI Task Actions): AI service layer, validation layer, action executor layer, structured output schema.
- **Spec 005** (AI Conversation Memory): Conversation and Message models, ConversationService, context_builder, conversation endpoints.
- **OpenAI Embeddings API**: For generating message embeddings (`text-embedding-3-small`).
- **OpenAI Chat Completions API**: For AI response generation (existing from Phase 4).
- **Environment variable** `OPENAI_API_KEY` (existing).
- **Environment variable** `OPENAI_EMBEDDING_MODEL` (new, default `text-embedding-3-small`).
- **Environment variable** `SEMANTIC_MEMORY_TOP_K` (new, default 5).
- **Optional**: pgvector PostgreSQL extension for optimized vector operations.
