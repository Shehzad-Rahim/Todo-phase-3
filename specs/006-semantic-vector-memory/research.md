# Research: Semantic Vector Memory

**Feature**: 006-semantic-vector-memory
**Date**: 2026-02-17

## RQ-1: How does the OpenAI Embeddings API work with the existing SDK?

**Decision**: Use the existing `AsyncOpenAI` client from `ai_service.py` with `client.embeddings.create()`.

**Rationale**: The project already uses `AsyncOpenAI` (v1.40+) as a module-level singleton. The same client supports both chat completions and embeddings — different endpoints, same auth and connection pool.

**Key facts**:
- Model: `text-embedding-3-small` outputs 1536-dimensional float vectors
- Latency: 50-200ms per call (short text, typical todo messages)
- Token limit: 8,191 tokens (far exceeds typical message length)
- Cost: $0.020 per 1M tokens (negligible for a todo app)
- Async: Fully supported via `await client.embeddings.create()`
- Dimensionality reduction: Supported via `dimensions` param, but we use full 1536

**API call pattern**:
```python
response = await client.embeddings.create(
    model="text-embedding-3-small",
    input="User message text",
)
embedding = response.data[0].embedding  # list[float], len=1536
```

**Error handling**: Return `None` on any failure. Catch `APITimeoutError`, `APIConnectionError`, `RateLimitError`, `APIStatusError`. Message persists with null embedding; pipeline continues with Phase 5 fallback context.

**Alternatives considered**: Separate embedding client with shorter timeout (10s). Rejected — shared client with 30s timeout is simpler and embedding calls complete in <1s normally.

---

## RQ-2: Does Neon PostgreSQL support pgvector?

**Decision**: Yes, use pgvector as the primary approach. Enable at startup with `CREATE EXTENSION IF NOT EXISTS vector`.

**Rationale**: Neon actively promotes pgvector support. It is available on all tiers including free. The `vector(1536)` column type provides native cosine distance (`<=>` operator), HNSW indexing, and compact storage.

**Key facts**:
- Neon supports pgvector 0.7.x+ on all tiers
- Enable: `CREATE EXTENSION IF NOT EXISTS vector`
- Max dimensions: 2000 (sufficient for 1536)
- Operators: `<=>` (cosine distance), `<->` (L2), `<#>` (inner product)
- Python package: `pgvector>=0.3.0` (provides `pgvector.sqlalchemy.Vector` type)

**Detection at startup**:
```python
from sqlalchemy import text
result = conn.execute(text("SELECT 1 FROM pg_extension WHERE extname = 'vector'"))
pgvector_available = result.fetchone() is not None
```

**Alternatives considered**: External vector databases (Pinecone, Weaviate). Rejected — out of scope per spec, and pgvector is sufficient for per-conversation search at expected scale.

---

## RQ-3: How to define the embedding column in SQLModel?

**Decision**: Use `sa_column=Column(Vector(1536))` with conditional import fallback to `ARRAY(Float)`.

**Rationale**: SQLModel supports SQLAlchemy `Column` overrides via the `sa_column` parameter. Conditional import at module level determines column type based on pgvector availability.

**Pattern**:
```python
try:
    from pgvector.sqlalchemy import Vector
    PGVECTOR_AVAILABLE = True
except ImportError:
    PGVECTOR_AVAILABLE = False

class Message(SQLModel, table=True):
    embedding: Any | None = Field(
        default=None,
        sa_column=Column(
            Vector(1536) if PGVECTOR_AVAILABLE else ARRAY(Float),
            nullable=True,
        ),
    )
```

**Alternatives considered**:
1. Runtime column override on `__table__` before `create_all()` — more complex, fragile
2. Raw SQL DDL for embedding column — bypasses ORM, harder to maintain
3. JSON text column — slower queries due to parsing overhead

Chosen approach (conditional import) is simplest and aligns with Python import-time detection.

---

## RQ-4: How to perform similarity search?

**Decision**: Use pgvector's `<=>` cosine distance operator via raw SQL. Fallback to Python-side cosine similarity with `math` module.

**Rationale**: Raw SQL with the `<=>` operator is the most reliable approach — avoids ORM abstraction issues with vector types. For fallback, pure Python `math` module avoids adding numpy as a dependency.

**pgvector query pattern**:
```sql
SELECT m.id, m.content, m.created_at,
    1 - (m.embedding <=> :query_embedding::vector) AS similarity
FROM message m
JOIN conversation c ON m.conversation_id = c.id
WHERE m.conversation_id = :conversation_id
  AND c.user_id = :user_id
  AND m.role = 'user'
  AND m.embedding IS NOT NULL
  AND m.id != :exclude_message_id
ORDER BY m.embedding <=> :query_embedding::vector
LIMIT :top_k
```

**Fallback pattern** (no pgvector):
```python
import math

def cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)
```

**Performance at expected scale** (<100 messages per conversation):
- pgvector: ~1-5ms
- Fallback (Python): ~5-20ms
- Both within SC-004's 500ms budget (embedding API call dominates at ~100-200ms)

**Alternatives considered**: numpy for batch cosine similarity. Rejected — adds dependency for negligible gain at conversation scale.

---

## RQ-5: What index type for pgvector?

**Decision**: HNSW (Hierarchical Navigable Small World) with `vector_cosine_ops`.

**Rationale**: HNSW can be built on empty tables (critical since Phase 6 introduces the column), has better recall without tuning, and doesn't need reindexing as data grows. IVFFlat requires data at build time and tuning of `lists`/`probes` parameters.

**Index creation**:
```sql
CREATE INDEX IF NOT EXISTS ix_message_embedding_hnsw
ON message USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);
```

**Note**: Index is optional at conversation scale. It becomes important only at thousands+ of messages in a single search scope. Create it for correctness and future-proofing; it won't hurt at small scale.

**Alternatives considered**: IVFFlat — rejected because it cannot be built on an empty table and requires tuning.

---

## RQ-6: How to build hybrid context (semantic + recent window)?

**Decision**: Retrieve top-K semantic results and recent M messages independently, merge with deduplication, sort chronologically.

**Rationale**: Pure semantic retrieval may miss recent conversational flow. Pure recent window (Phase 5) misses old relevant context. Hybrid gives both.

**Algorithm**:
1. Get top-K semantically similar messages (user messages with embeddings)
2. Get recent M messages from Phase 5 sliding window (all roles)
3. Merge: create a set of message IDs from both sets
4. Deduplicate: if a message appears in both, keep only one copy
5. Sort merged messages by `created_at` ascending (chronological)
6. Assemble context: [system_prompt] + [sorted merged messages] + [current user message]

**Key insight**: The current user message's embedding serves dual purpose — used for similarity search AND stored on the message record. Generate once, use for both. This avoids a redundant API call.

**Alternatives considered**:
1. Replace Phase 5 context builder entirely — rejected, breaks backward compatibility
2. Sequential: semantic first, then fill remaining slots with recent — more complex, less transparent
3. Weighted scoring — over-engineered for this use case

---

## RQ-7: How to handle the embedding in the send-message pipeline?

**Decision**: Generate embedding after message persistence, before context building. On failure, proceed with null embedding and Phase 5 fallback.

**Pipeline modification** (existing steps in **bold**, new steps in *italic*):

1. **Validate conversation ownership (404/403)**
2. **Persist user message BEFORE AI call**
3. *Generate embedding for user message*
4. *Store embedding on message record (null if failed)*
5. *Build hybrid context (semantic retrieval + recent window)*
6. **Call AI service with context**
7. **Validate AI response**
8. **Execute validated action**
9. **Persist assistant message (no embedding — FR-003)**
10. **Return response**

**Failure mode**: If step 3 fails, embedding is null. Step 5 falls back to Phase 5 recent-window only (FR-032). Steps 6-10 proceed normally. The user never sees an error from embedding failure.

**Alternatives considered**: Generate embedding concurrently with AI call using `asyncio.gather()`. Rejected — adds complexity, and the embedding is needed BEFORE the AI call (for similarity search in step 5).
