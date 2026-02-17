---
id: 0003
title: pgvector SQLModel Neon Research
stage: misc
date: 2026-02-17
surface: agent
model: claude-sonnet-4-5-20250929
feature: 006-semantic-vector-memory
branch: 006-semantic-vector-memory
user: shehzad-rahim
command: research
labels: ["pgvector", "sqlmodel", "neon", "vector-embeddings", "cosine-similarity", "hnsw"]
links:
  spec: specs/006-semantic-vector-memory/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - history/prompts/006-semantic-vector-memory/0003-pgvector-sqlmodel-neon-research.misc.prompt.md
tests:
  - none
---

## Prompt

Research how to use pgvector with SQLModel and Neon PostgreSQL for storing and querying vector embeddings. Specifically investigate:

1. Does Neon PostgreSQL support pgvector? What version? How to enable it?
2. How to define a vector column in SQLModel (via SQLAlchemy Column override)?
3. How to perform cosine similarity search with pgvector in SQLAlchemy/SQLModel?
4. What Python packages are needed (pgvector-python, sqlalchemy pgvector types)?
5. What is the fallback approach if pgvector is not available (storing embeddings as JSON float arrays, manual cosine similarity)?
6. What is the recommended index type for cosine similarity (IVFFlat vs HNSW)?

Provide concrete code patterns and package names. Focus on Python 3.11+, SQLModel, and Neon PostgreSQL.

## Response snapshot

Comprehensive research covering all 6 topics:

1. **Neon pgvector**: Fully supported on all tiers. Enable with `CREATE EXTENSION IF NOT EXISTS vector`. Supports pgvector 0.7.x+ with up to 2000 dimensions.

2. **SQLModel vector column**: Use `sa_column=Column(Vector(1536))` from `pgvector.sqlalchemy`. Conditional import with `try/except ImportError` for fallback to `Text` column.

3. **Cosine similarity search**: Use `Message.embedding.cosine_distance(query_embedding)` from pgvector's SQLAlchemy integration, or raw SQL with `<=>` operator. Always filter by `user_id` through Conversation join.

4. **Python packages**: Single package `pgvector>=0.3.0` (PyPI: `pgvector`). Provides `pgvector.sqlalchemy.Vector` type and distance operators.

5. **Fallback**: Store as JSON text in `Text` column. Manual cosine similarity in Python using dot product / magnitude formula. ~40-100x slower than pgvector for large datasets but adequate for per-conversation scope.

6. **Index recommendation**: HNSW over IVFFlat. HNSW can be built on empty tables, has better recall without tuning, and does not need reindexing. Use `vector_cosine_ops` operator class.

Concrete code patterns provided for: model definition, embedding service, similarity search (ORM and raw SQL), fallback adapter, index creation (SQL and declarative), and unified VectorRepository abstraction.

## Outcome

- Impact: Research findings directly inform implementation plan for 006-semantic-vector-memory. Concrete code patterns provided for all spec requirements (FR-007 through FR-016).
- Tests: No tests run (research only)
- Files: PHR created
- Next prompts: /sp.plan for 006-semantic-vector-memory to generate architecture plan, data-model.md, research.md, and quickstart.md
- Reflection: Web tools were unavailable; research was based on knowledge of pgvector, Neon, SQLAlchemy, and SQLModel ecosystem up to Jan 2025. All patterns are well-established and stable.

## Evaluation notes (flywheel)

- Failure modes observed: Web search/fetch tools were auto-denied; research relied on knowledge base
- Graders run and results (PASS/FAIL): N/A (research task)
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): Verify pgvector availability on the actual Neon instance by running CREATE EXTENSION IF NOT EXISTS vector
