---
id: 0002
title: Cosine Similarity Implementation Research
stage: general
date: 2026-02-17
surface: agent
model: claude-sonnet-4-5-20250929
feature: 006-semantic-vector-memory
branch: 006-semantic-vector-memory
user: user
command: research
labels: ["cosine-similarity", "pgvector", "sqlalchemy", "embedding", "vector-search", "postgresql"]
links:
  spec: specs/006-semantic-vector-memory/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/006-semantic-vector-memory/spec.md
  - backend/app/models/message.py
  - backend/app/core/database.py
  - backend/app/core/config.py
  - backend/app/services/context_builder.py
  - backend/requirements.txt
tests:
  - none
---

## Prompt

Research patterns for implementing cosine similarity search in Python with PostgreSQL when pgvector may or may not be available. Specifically:

1. How to compute cosine similarity between two float arrays in pure Python (numpy or manual)?
2. How to implement cosine similarity in raw SQL for PostgreSQL without pgvector?
3. Best approach for a dual-mode implementation: use pgvector when available, fall back to float array + manual computation when not?
4. How to detect at runtime whether pgvector extension is enabled in PostgreSQL?
5. What is the performance difference between pgvector's native cosine distance operator (<=> for cosine) vs. manual SQL computation?
6. How to handle the embedding column type conditionally (Vector type vs JSON/ARRAY type)?

Focus on practical patterns that work with SQLAlchemy and SQLModel.

## Response snapshot

Comprehensive research covering 6 areas: (1) Pure Python cosine similarity using math module (recommended over numpy to avoid dependency), (2) Raw SQL using float8[] + unnest with aggregation for dot product / norm computation, (3) Protocol-based VectorRepository with PgVectorRepository and ArrayFallbackRepository implementations selected by factory at startup, (4) Runtime detection via SELECT FROM pg_extension WHERE extname='vector' cached at startup, (5) Performance comparison showing both approaches fit within 500ms budget at conversation scale (<100 rows), (6) Runtime column type override on Message.__table__ before create_all() as the recommended pattern. Key recommendation: use Pattern A (runtime column override) with float8[] fallback column type, detect pgvector once at startup, and wire the correct repository implementation via factory function.

## Outcome

- Impact: Research completed covering all 6 implementation pattern areas for the dual-mode pgvector/fallback approach
- Tests: none (research only)
- Files: Read existing codebase files for context; no files modified
- Next prompts: Create architectural plan (sp.plan), generate implementation tasks (sp.tasks)
- Reflection: The manual SQL fallback approach is entirely adequate at conversation scale; pgvector provides future scalability but is not a hard requirement

## Evaluation notes (flywheel)

- Failure modes observed: none
- Graders run and results (PASS/FAIL): N/A
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): Proceed to implementation plan using these patterns
