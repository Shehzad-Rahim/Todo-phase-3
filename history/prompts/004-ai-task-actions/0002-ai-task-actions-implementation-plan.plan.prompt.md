---
id: 0002
title: AI Task Actions Implementation Plan
stage: plan
date: 2026-02-16
surface: agent
model: claude-sonnet-4-5-20250929
feature: 004-ai-task-actions
branch: 004-ai-task-actions
user: architect
command: /sp.plan
labels: ["plan", "ai", "task-actions", "phase-4", "architecture"]
links:
  spec: specs/004-ai-task-actions/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/004-ai-task-actions/plan.md
  - specs/004-ai-task-actions/research.md
  - specs/004-ai-task-actions/data-model.md
  - specs/004-ai-task-actions/quickstart.md
  - specs/004-ai-task-actions/contracts/ai-action.yaml
tests:
  - none
---

## Prompt

/sp.plan (no arguments — auto-detected feature 004-ai-task-actions from branch context)

## Response snapshot

Generated complete implementation plan for 004-ai-task-actions. Phase 0 research resolved 7 research questions: OpenAI Structured Outputs for JSON enforcement, AsyncOpenAI with .parse() for Python client, dynamic system prompt with task context injection, multi-layer error handling, 30s timeout with no retries, gpt-4o as default model, two-phase validation. Phase 1 produced data-model.md (no new DB tables, 4 new Pydantic schemas), OpenAPI contract (ai-action.yaml with full request/response/error specs), quickstart.md, and the plan.md itself. Constitution check passed on all 15 principles (V marked PARTIAL with documented justification: building block for future Agent SDK layer). Architecture defines 3-layer pipeline: AI Service -> Validator -> Executor. 4 new files, 3 modified files. Agent context updated in CLAUDE.md.

## Outcome

- ✅ Impact: Complete implementation plan with 6 artifacts ready for /sp.tasks
- 🧪 Tests: N/A (planning phase, no code)
- 📁 Files: plan.md, research.md, data-model.md, quickstart.md, contracts/ai-action.yaml
- 🔁 Next prompts: /sp.tasks to generate implementation tasks
- 🧠 Reflection: Research phase validated that OpenAI Structured Outputs is the correct approach for enforcing JSON schema at the token level. Key insight: OpenAI strict mode does NOT support minLength/maxLength, so two-phase validation (OpenAI + app-layer) is mandatory.

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): Constitution Check PASS (15/15 principles evaluated)
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
