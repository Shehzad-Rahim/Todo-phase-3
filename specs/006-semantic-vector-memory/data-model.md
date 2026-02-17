# Data Model: Semantic Vector Memory

**Feature**: 006-semantic-vector-memory
**Date**: 2026-02-17

## Entity Changes

### Message (Extended — Phase 5 → Phase 6)

Phase 5 defined the Message table. Phase 6 adds one nullable field.

| Field | Type | Nullable | Notes |
|-------|------|----------|-------|
| id | int (PK, auto-increment) | No | Unchanged from Phase 5 |
| conversation_id | int (FK → conversation.id) | No | Unchanged from Phase 5 |
| role | str | No | "user" or "assistant" — unchanged |
| content | str | No | Message text — unchanged |
| created_at | datetime | No | UTC timestamp — unchanged |
| **embedding** | **vector(1536) / float[]** | **Yes** | **NEW: 1536-dim float vector for user messages. Null for assistant messages and failed embeddings.** |

**Relationship**: Unchanged — belongs to `Conversation` via `conversation_id` FK.

**Column type logic**:
- If `pgvector` Python package is importable: `Vector(1536)` from `pgvector.sqlalchemy`
- Otherwise: `ARRAY(Float)` from `sqlalchemy`
- Determined at import time via `try/except ImportError`

### Conversation (Unchanged)

No changes from Phase 5. The `user_id` field continues to provide ownership scoping for all vector search queries (via JOIN to Message).

### Task (Unchanged)

No changes from Phase 2.

## ER Diagram

```
┌─────────────┐       ┌──────────────────┐       ┌──────────────┐
│ Conversation │       │     Message      │       │     Task     │
├─────────────┤       ├──────────────────┤       ├──────────────┤
│ id (PK)     │──1:N──│ id (PK)          │       │ id (PK, UUID)│
│ user_id     │       │ conversation_id  │       │ user_id      │
│ created_at  │       │ role             │       │ title        │
└─────────────┘       │ content          │       │ is_completed │
                      │ created_at       │       │ created_at   │
                      │ embedding (NEW)  │       │ updated_at   │
                      └──────────────────┘       └──────────────┘

Ownership chain: user_id → Conversation → Message (embedding)
Vector search scoping: JOIN conversation ON message.conversation_id = conversation.id WHERE conversation.user_id = :user_id
```

## Validation Rules

| Rule | Field | Constraint |
|------|-------|-----------|
| Embedding only for user messages | embedding | MUST be null when role="assistant" (FR-003) |
| Embedding nullable | embedding | MUST be nullable to handle generation failures (FR-004) |
| Embedding dimensionality | embedding | MUST be 1536 floats when non-null (FR-010) |
| User isolation | embedding queries | All similarity searches MUST filter by user_id via Conversation JOIN (FR-027) |
| Cascade deletion | embedding | Deleted with parent Message via existing cascade (no orphaned vectors) |

## Index

When pgvector is available:

```sql
CREATE INDEX IF NOT EXISTS ix_message_embedding_hnsw
ON message USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);
```

This HNSW index accelerates cosine similarity search. Optional at conversation scale (<100 messages) but included for correctness.

## Migration Notes

- The `embedding` column is added via `SQLModel.metadata.create_all()` which is idempotent for new columns
- Existing messages (from Phase 5) will have `embedding = NULL` — the system falls back to Phase 5 context for these conversations (FR-032)
- No data migration needed — embeddings are generated only for new messages going forward
