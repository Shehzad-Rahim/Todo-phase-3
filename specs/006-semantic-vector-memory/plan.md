# Implementation Plan: Semantic Vector Memory

**Branch**: `006-semantic-vector-memory` | **Date**: 2026-02-17 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/006-semantic-vector-memory/spec.md`

## Summary

Upgrade conversational memory from Phase 5's simple recent-message window to semantic vector memory. User messages are embedded via OpenAI's `text-embedding-3-small` model and stored with pgvector. When the AI processes a message, a hybrid context builder retrieves both the top-K semantically similar past messages and the most recent M messages, deduplicates them, and assembles chronologically-ordered context. An optional debug endpoint exposes retrieval results for testing. All vector operations are scoped by user. Embedding failures fall back gracefully to Phase 5 behavior.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI, SQLModel, openai>=1.40.0 (existing), pgvector>=0.3.0 (new), pydantic, pyjwt
**Storage**: Neon Serverless PostgreSQL with pgvector extension (existing database; one column added to `message` table)
**Testing**: pytest (contract + integration tests)
**Target Platform**: Linux server (containerized)
**Project Type**: Web application (backend only for this spec)
**Performance Goals**: Embedding generation + similarity search < 500ms additional latency over Phase 5 (SC-004)
**Constraints**: Stateless server, 30s OpenAI timeout, pgvector preferred with float-array fallback, configurable top-K (default 5) and memory window (default 10)
**Scale/Scope**: Single-user personal todo app; per-conversation search typically <100 messages

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Layered Architecture | PASS | Embedding service is a new service layer. Vector repository handles DB operations. Context builder assembles AI prompt. No layer bypass. |
| II. Stateless Server | PASS | Embeddings stored in DB. No in-memory caches. Similarity search reconstructed per-request from DB state. Restart-safe. |
| III. Authentication Model | PASS | JWT validated via existing `CurrentUserId` on all endpoints including debug. Bearer token only. |
| IV. MCP Tool Contract Rules | N/A | This spec does not introduce MCP tools. |
| V. Agent Behavior Rules | PARTIAL | Same as Spec 004/005: uses OpenAI APIs directly (Chat Completions + Embeddings). Does not introduce Agents SDK. Building block for future Agent Layer. |
| VI. Conversation Engine Rules | PASS | Conversation state reconstructed from DB on every request. Embedding generation happens within request lifecycle. No held runtime state. |
| VII. Spec Separation | PASS | Spec 006 defines one boundary: semantic vector memory for conversations. Enhances Spec 005 without overlapping. |
| VIII. Database Integrity | PASS | Extends Message model with nullable embedding field. User ownership enforced via Conversation JOIN in all queries. Cascade deletion preserves referential integrity. |
| IX. Error Handling | PASS | Embedding failures return None (graceful fallback). Debug endpoint returns structured JSON errors. No stack traces. |
| X. NL Command Interpretation | PASS | Same intent mapping as Spec 004. Semantic context improves accuracy but does not change action types. |
| XI. Development Workflow | PASS | Following spec → plan → tasks → implement workflow. |
| XII. Prohibited Practices | PASS | No in-memory state, no hardcoded user IDs, spec precedes implementation. |
| XIII. Scalability | PASS | Stateless endpoints, DB-backed state, pgvector index scales to millions of vectors, no sticky sessions. |
| XIV. Determinism | PASS | Given the same embeddings, similarity search is deterministic. Same conversation state produces same context. |
| XV. Deliverable Structure | PASS | Code in `/backend/app/`. Spec in `/specs/006-semantic-vector-memory/`. |

**Constitution V note**: Same rationale as Spec 004/005. This spec extends the OpenAI integration with the Embeddings API. The Agents SDK is designated for the full Agent Layer (future spec). Spec 006 builds the semantic memory capability that the Agent Layer will leverage.

## Project Structure

### Documentation (this feature)

```text
specs/006-semantic-vector-memory/
├── plan.md              # This file
├── spec.md              # Feature specification
├── research.md          # Phase 0 research findings (7 research questions)
├── data-model.md        # Phase 1 data model (Message extension)
├── quickstart.md        # Phase 1 quickstart guide
├── contracts/
│   └── memory-debug.yaml  # Phase 1 OpenAPI contract (debug endpoint)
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
│   │       ├── ai.py                 # Existing (unchanged)
│   │       └── conversations.py      # MODIFIED: add embedding to pipeline, add debug endpoint
│   ├── auth/                         # Existing (unchanged)
│   ├── core/
│   │   ├── config.py                 # MODIFIED: add embedding model + top-K settings
│   │   └── database.py               # MODIFIED: enable pgvector extension at startup
│   ├── models/
│   │   ├── __init__.py               # Existing (unchanged — Message already exported)
│   │   ├── task.py                   # Existing (unchanged)
│   │   ├── conversation.py           # Existing (unchanged)
│   │   └── message.py                # MODIFIED: add nullable embedding field
│   ├── schemas/
│   │   ├── ai.py                     # Existing (unchanged)
│   │   ├── conversation.py           # Existing (unchanged)
│   │   └── memory_debug.py           # NEW: MemoryDebugResponse schema
│   ├── services/
│   │   ├── task_service.py           # Existing (unchanged)
│   │   ├── ai_service.py             # Existing (unchanged)
│   │   ├── ai_validator.py           # Existing (unchanged)
│   │   ├── ai_executor.py            # Existing (unchanged)
│   │   ├── conversation_service.py   # MODIFIED: add method to update message embedding
│   │   ├── context_builder.py        # MODIFIED: hybrid context (semantic + recent window)
│   │   ├── embedding_service.py      # NEW: OpenAI embedding generation
│   │   └── vector_repository.py      # NEW: similarity search (pgvector + fallback)
│   └── main.py                       # Existing (unchanged — router already registered)
├── requirements.txt                  # MODIFIED: add pgvector>=0.3.0
└── .env.example                      # MODIFIED: add OPENAI_EMBEDDING_MODEL, SEMANTIC_MEMORY_TOP_K
```

**Structure Decision**: Web application structure (backend only). Two new files (`embedding_service.py`, `vector_repository.py`), one new schema file, five modified files. One new dependency (`pgvector`).

## Key Technical Decisions

### 1. Embedding Storage: pgvector Vector(1536) with ARRAY(Float) Fallback

The Message model extends with a nullable `embedding` field. At import time, Python checks if the `pgvector` package is available. If yes, the column uses `Vector(1536)`. If not, it falls back to `ARRAY(Float)`. This conditional import pattern is simplest — no runtime detection or column overrides needed.

### 2. Similarity Search: Raw SQL with pgvector Operator

Using raw SQL with the `<=>` cosine distance operator ensures reliable behavior. The ORM's vector type support can be brittle. Raw SQL also makes the user_id scoping explicit via a JOIN to the conversation table. The fallback path loads all embeddings and computes cosine similarity in Python.

### 3. Hybrid Context Builder: Semantic + Recent Window

The context builder merges two retrieval sources: (1) top-K semantically similar user messages and (2) recent M messages from Phase 5's sliding window. Messages appearing in both sets are deduplicated. The final context is sorted chronologically by `created_at`. This preserves both topical relevance and conversational flow.

### 4. Single Embedding Generation Per Message

The embedding for the current user message serves dual purpose: stored on the message record AND used as the query vector for similarity search. One API call, two uses. This is a key optimization that keeps latency within the 500ms budget.

### 5. Graceful Fallback at Every Layer

Every new component has a fallback path:
- Embedding generation fails → null embedding, message persists normally
- Similarity search fails → fall back to Phase 5 recent-window context
- No embeddings in conversation → Phase 5 behavior transparently
- pgvector not available → ARRAY(Float) + Python-side similarity

### 6. HNSW Index for Future Scale

Create an HNSW index on the embedding column at startup (via raw DDL after pgvector extension). HNSW can be built on empty tables and doesn't need reindexing. At conversation scale (<100 messages) it provides negligible speedup, but it's correct to include for when conversations grow.

## Request Flow: Send Message with Semantic Context

```
Client → POST /api/v1/conversations/{id}/messages
  │
  ├─ 1. Validate JWT (CurrentUserId)
  ├─ 2. Validate conversation ownership (ConversationService.get_conversation → 404/403)
  ├─ 3. Persist user message (ConversationService.add_message)
  ├─ 4. Generate embedding (EmbeddingService.generate_embedding → list[float] | None)
  ├─ 5. Store embedding on message (ConversationService.update_message_embedding)
  ├─ 6. Build hybrid context:
  │     ├─ 6a. Similarity search (VectorRepository.search_similar → top-K messages)
  │     ├─ 6b. Recent messages (ConversationService.get_recent_messages → last M)
  │     ├─ 6c. Merge + deduplicate + sort chronologically
  │     └─ 6d. Assemble: [system_prompt] + [merged messages] + [current message]
  ├─ 7. Call AI service (interpret_message with context)
  ├─ 8. Validate AI response (validate_action)
  ├─ 9. Execute action (execute_action)
  ├─ 10. Persist assistant message (no embedding)
  └─ 11. Return AIActionResponse
```

**Failure modes**:
- Step 4 fails: embedding = None, step 6a returns empty, context falls back to 6b only
- Step 6a fails: empty semantic results, context uses 6b only
- Steps 7-9 fail: existing error handling from Phase 5 (503/500)

## Request Flow: Debug Semantic Memory

```
Client → GET /api/v1/conversations/{id}/memory/debug?q=<query>
  │
  ├─ 1. Validate JWT (CurrentUserId)
  ├─ 2. Validate conversation ownership (404/403)
  ├─ 3. Generate embedding for query (EmbeddingService)
  ├─ 4. Similarity search (VectorRepository.search_similar)
  └─ 5. Return MemoryDebugResponse { retrieved_message_ids, similarity_scores }
```
