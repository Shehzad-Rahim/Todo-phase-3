---
id: "0002"
title: "OpenAI Embeddings API Research"
stage: spec
date: 2026-02-17
surface: agent
model: claude-sonnet-4-5-20250929
feature: 006-semantic-vector-memory
branch: 006-semantic-vector-memory
user: shehzad-rahim
command: research
labels: ["openai", "embeddings", "text-embedding-3-small", "api-research", "phase-6"]
links:
  spec: specs/006-semantic-vector-memory/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/006-semantic-vector-memory/research.md
tests:
  - N/A (research only, no code changes)
---

## Prompt

Research the OpenAI Embeddings API for text-embedding-3-small model. Specifically investigate:

1. What is the exact API call signature using the openai Python SDK (v1.40+)?
2. What is the output dimensionality of text-embedding-3-small? (Expected: 1536)
3. What is the typical latency for a single embedding call?
4. What is the pricing per token?
5. How to handle errors (timeouts, rate limits, API errors) gracefully?
6. Can you use the AsyncOpenAI client for embeddings (async def)?
7. What is the input token limit?
8. Does the SDK support the `dimensions` parameter for dimensionality reduction?

Provide concrete Python code examples using the openai SDK.

## Response snapshot

Created comprehensive research document at `specs/006-semantic-vector-memory/research.md` covering 8 research questions with concrete Python code examples for each.

**Key findings:**
- RQ-1: Full API call signature for both sync (`OpenAI`) and async (`AsyncOpenAI`) clients documented, including all parameters (`model`, `input`, `encoding_format`, `dimensions`, `user`)
- RQ-2: Output dimensionality confirmed as 1536 dimensions for text-embedding-3-small
- RQ-3: Typical latency 50-200ms for single short text; well within the 500ms SC-004 budget
- RQ-4: Pricing is $0.020 per 1M tokens (~$0.10/month for 100K messages)
- RQ-5: Complete error handling with all SDK exception types (`APITimeoutError`, `APIConnectionError`, `RateLimitError`, `APIStatusError`), returning None for graceful fallback per FR-004/FR-033
- RQ-6: AsyncOpenAI fully supports embeddings; recommended to reuse existing client from ai_service.py
- RQ-7: Input token limit is 8,191 tokens; far exceeds typical todo app message length
- RQ-8: `dimensions` parameter supported for Matryoshka dimensionality reduction; recommend keeping 1536 default per FR-010

Includes complete reference implementation for `generate_embedding()` function and required config addition (`openai_embedding_model` setting).

## Outcome

- Impact: Research document provides all technical details needed for embedding service implementation
- Tests: N/A (research only)
- Files: 1 created (specs/006-semantic-vector-memory/research.md)
- Next prompts: /sp.plan to generate architectural plan, then /sp.tasks for implementation tasks
- Reflection: The openai SDK v1.40+ provides clean, well-typed APIs for embeddings. The AsyncOpenAI client is a natural fit given the existing async FastAPI architecture. Key insight: the same embedding generated for the current user message serves dual purpose — both for similarity search (query vector) and for storage (persisted on message) — avoiding a redundant API call.

## Evaluation notes (flywheel)

- Failure modes observed: WebSearch and WebFetch tools were unavailable; research relied on knowledge base (cutoff Jan 2025). Pricing and latency figures should be verified against current OpenAI documentation before production.
- Graders run and results (PASS/FAIL): N/A (research document)
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): Verify pricing at https://openai.com/api/pricing/ before implementation
