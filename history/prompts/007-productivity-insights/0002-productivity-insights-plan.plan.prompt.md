---
id: "0002"
title: Productivity Insights Plan
stage: plan
date: 2026-02-17
surface: agent
model: claude-sonnet-4-5-20250929
feature: 007-productivity-insights
branch: 007-productivity-insights
user: shehzad-rahim
command: /sp.plan
labels: ["plan", "productivity-insights", "analytics", "ai-insights", "backend"]
links:
  spec: specs/007-productivity-insights/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/007-productivity-insights/plan.md
  - specs/007-productivity-insights/research.md
  - specs/007-productivity-insights/data-model.md
  - specs/007-productivity-insights/quickstart.md
  - specs/007-productivity-insights/contracts/insights.yaml
tests:
  - N/A (planning phase)
---

## Prompt

/sp.plan

## Response snapshot

Generated complete implementation plan for 007-productivity-insights:

- **Phase 0 (Research)**: 6 research questions answered — analytics computation patterns, Structured Outputs reuse, system prompt design, client singleton strategy, graceful fallback, configuration pattern.
- **Phase 1 (Design)**: Data model (no schema changes, 2 computed entities), API contract (OpenAPI 3.1 with 3 examples), quickstart guide, full plan.md with constitution check (9/9 PASS).

**Key design decisions**:
- D1: Python-side aggregation over SQL — single query + in-memory computation for simplicity
- D2: Separate service files — `insights_service.py` (deterministic) + `insights_ai_service.py` (AI)
- D3: Own AsyncOpenAI singleton — decoupled from Phase 4's ai_service
- D4: Overdue = pending tasks older than configurable threshold (no `due_date` field)
- D5: Completion time = `updated_at - created_at` proxy

**Architecture**: 4 new files, 3 modified files. Request flow: JWT → fetch tasks → compute metrics → AI call → fallback → response.

## Outcome

- ✅ Impact: Complete implementation plan ready for /sp.tasks. All constitution checks pass. All design artifacts generated.
- 🧪 Tests: N/A (planning phase)
- 📁 Files: 5 files created (plan.md, research.md, data-model.md, quickstart.md, contracts/insights.yaml)
- 🔁 Next prompts: /sp.tasks to generate task list, then /sp.implement
- 🧠 Reflection: Clean mapping from spec FRs to implementation. The Python-side aggregation decision avoids SQL complexity while staying within constitution's determinism requirement. The separate service files maintain Phase 4/7 independence. No schema changes keeps this spec clean and independent.

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): Constitution check 9/9 PASS, all plan sections complete
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
