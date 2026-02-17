---
id: "0004"
title: Semantic Vector Memory Plan
stage: plan
date: 2026-02-17
surface: agent
model: claude-sonnet-4-5-20250929
feature: 006-semantic-vector-memory
branch: 006-semantic-vector-memory
user: shehzad-rahim
command: /sp.plan
labels: ["planning", "semantic-memory", "pgvector", "embeddings", "architecture"]
links:
  spec: specs/006-semantic-vector-memory/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/006-semantic-vector-memory/plan.md
  - specs/006-semantic-vector-memory/research.md
  - specs/006-semantic-vector-memory/data-model.md
  - specs/006-semantic-vector-memory/contracts/memory-debug.yaml
  - specs/006-semantic-vector-memory/quickstart.md
tests:
  - N/A (planning phase — no code or tests)
---

## Prompt

/sp.plan

## Response snapshot

Executed implementation planning workflow for 006-semantic-vector-memory:

**Phase 0 — Research**: Dispatched 4 parallel research agents covering pgvector+SQLModel, OpenAI Embeddings API, existing backend structure, and cosine similarity patterns. Consolidated findings into research.md with 7 research questions (RQ-1 through RQ-7).

**Phase 1 — Design**: Generated 5 planning artifacts:
1. **research.md** — 7 RQs: OpenAI Embeddings API, Neon pgvector support, SQLModel embedding column, similarity search, HNSW index, hybrid context algorithm, pipeline modification
2. **plan.md** — Full implementation plan with constitution check (all 15 principles PASS/PARTIAL), project structure (3 new files, 6 modified), 6 key technical decisions, 2 request flow diagrams
3. **data-model.md** — Message entity extension with nullable embedding field (Vector(1536) / ARRAY(Float) fallback), ER diagram, validation rules, HNSW index DDL
4. **contracts/memory-debug.yaml** — OpenAPI 3.1.0 contract for GET /api/v1/conversations/{id}/memory/debug endpoint
5. **quickstart.md** — Environment setup, pgvector verification, test commands, 10-item architecture verification checklist

**6 Key Technical Decisions**:
1. pgvector Vector(1536) with ARRAY(Float) conditional import fallback
2. Raw SQL with `<=>` cosine distance operator for similarity search
3. Hybrid context builder: semantic top-K + recent M window, deduplicated, chronologically sorted
4. Single embedding generation per message (dual purpose: store + query)
5. Graceful fallback at every layer (embedding failure → Phase 5 behavior)
6. HNSW index for future scale (build on empty table, no tuning needed)

## Outcome

- ✅ Impact: Complete implementation plan ready for /sp.tasks phase. All design artifacts generated and validated against constitution.
- 🧪 Tests: N/A (planning phase)
- 📁 Files: 5 artifacts created (plan.md, research.md, data-model.md, memory-debug.yaml, quickstart.md)
- 🔁 Next prompts: /sp.tasks to generate implementation tasks from plan
- 🧠 Reflection: Parallel research agents significantly accelerated Phase 0. Consolidating 4 agent outputs into a single coherent research.md required careful deduplication. The hybrid context builder design (semantic + recent window) elegantly preserves backward compatibility with Phase 5.

## Evaluation notes (flywheel)

- Failure modes observed: Subagent timeout on first wait (resolved by re-waiting). Duplicate PHR IDs created by independent subagents (0002 used twice). Subagent wrote partial research.md that needed consolidation.
- Graders run and results (PASS/FAIL): Constitution check 15/15 PASS (V is PARTIAL, same as Phase 4/5)
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): Assign unique PHR ID ranges to subagents to avoid collisions
