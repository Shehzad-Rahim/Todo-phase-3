---
id: 0001
title: Phase II III Constitution Amendment
stage: constitution
date: 2026-02-16
surface: agent
model: claude-sonnet-4-5-20250929
feature: none
branch: main
user: architect
command: /sp.constitution
labels: ["constitution", "phase-ii", "phase-iii", "amendment", "governance"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - .specify/memory/constitution.md
tests:
  - none
---

## Prompt

/sp.constitution

# Spec Constitution
# Todo AI System – Phase II + Phase III
# Governs all specs in this repository

---

## 1. Architectural Principles

### 1.1 Layered Architecture (Strict Boundaries)

The system MUST follow this layered architecture:

Frontend (ChatKit UI)
    ↓
Chat API (FastAPI)
    ↓
Agent Layer (OpenAI Agents SDK)
    ↓
MCP Server (Official MCP SDK)
    ↓
Database (Neon PostgreSQL via SQLModel)

Each layer:
- Has a single responsibility
- Must not bypass lower layers
- Must not merge responsibilities across specs

No layer may directly access a non-adjacent layer.

---

## 2. Stateless Server Principle

The FastAPI server MUST remain stateless.

- No in-memory session storage
- No global conversation variables
- No in-process caching of conversation state
- No reliance on runtime memory between requests

All persistent state MUST be stored in the database:
- Tasks
- Conversations
- Messages

The server must be restart-safe.

---

## 3. Authentication Model

Authentication MUST follow:

- Better Auth for session management (frontend)
- JWT (HS256) for backend API authentication
- Authorization header using Bearer tokens
- No cookie-based backend authentication
- No credential-based CORS dependencies

Backend must validate JWT on every protected endpoint.

---

## 4. MCP Tool Contract Rules

All MCP tools MUST:

- Be stateless
- Accept explicit user_id
- Perform database operations directly
- Return structured JSON responses
- Handle errors gracefully
- Never mutate state outside database

Tools must NOT:
- Store state in memory
- Call the Agent layer
- Access HTTP context

Tool outputs must match declared schema exactly.

---

## 5. Agent Behavior Rules

The Agent Layer MUST:

- Use OpenAI Agents SDK only
- Use MCP tools exclusively for task operations
- Never perform direct DB writes
- Never embed business logic inside prompts

Agent behavior must follow deterministic mapping:

User Intent → Tool Selection → Tool Execution → Confirmation

Agent must:
- Confirm successful operations
- Gracefully handle tool errors
- Avoid hallucinating task IDs
- Always rely on tool output as source of truth

---

## 6. Conversation Engine Rules

The Chat API MUST:

On every request:
1. Fetch conversation history from database
2. Append new user message
3. Persist user message
4. Run agent with MCP tools
5. Persist assistant response
6. Return response
7. Hold no runtime state

Conversation reconstruction must be deterministic.

---

## 7. Spec Separation Rules

Each spec must define exactly one architectural boundary:

Spec 4 – MCP Server & Tools
Spec 5 – Agent Layer
Spec 6 – Stateless Chat API
Spec 7 – ChatKit Frontend

Specs MUST NOT overlap responsibilities.

If a feature crosses layers, it must be broken into multiple specs.

---

## 8. Database Integrity Rules

All database models MUST:

- Use SQLModel
- Use explicit relationships
- Enforce user_id ownership
- Support conversation resume after restart
- Include created_at and updated_at timestamps

No business logic may exist inside models.

---

## 9. Error Handling Standards

All layers must:

- Return structured JSON errors
- Avoid leaking stack traces
- Handle "task not found" gracefully
- Handle invalid JWT gracefully
- Handle invalid tool input gracefully

Agent must transform tool errors into user-friendly responses.

---

## 10. Natural Language Command Interpretation

The Agent MUST correctly map:

Create intents → add_task
List intents → list_tasks
Complete intents → complete_task
Delete intents → delete_task
Update intents → update_task

Ambiguous requests must trigger clarification, not hallucination.

---

## 11. Development Workflow (Mandatory)

All development MUST follow Agentic Dev Stack:

1. Write spec
2. Generate plan
3. Break into tasks
4. Implement via Claude Code
5. Review iterations

Manual coding outside this workflow is forbidden.

Prompts, iterations, and reasoning must be reviewable.

---

## 12. Prohibited Practices

The system MUST NOT:

- Store state in memory
- Mix MCP and Agent responsibilities
- Hardcode user IDs
- Perform direct DB writes from Agent
- Use cookie-based backend auth
- Rely on implicit session state
- Skip spec before implementation

---

## 13. Scalability Guarantees

The system architecture must:

- Support horizontal scaling
- Survive container restarts
- Work in serverless environments
- Require no sticky sessions

---

## 14. Determinism Requirement

All tool actions must be deterministic:
- Same input → same output
- No hidden side effects
- No hidden state

Agent decisions must be traceable via tool_calls log.

---

## 15. Deliverable Structure

Repository MUST contain:

/frontend
/backend
/specs
/migrations
README.md

Specs must be versioned and phase-labeled.

---

End of Constitution.

## Response snapshot

Constitution amended from v1.0.0 to v2.0.0 (MAJOR). Restructured from 5 core principles to 15 principles covering the full Phase II + Phase III architecture: Layered Architecture, Stateless Server, Authentication Model, MCP Tool Contracts, Agent Behavior, Conversation Engine, Spec Separation, Database Integrity, Error Handling, NL Command Interpretation, Development Workflow, Prohibited Practices, Scalability, Determinism, and Deliverable Structure. All original v1.0.0 principles were absorbed or expanded into the new structure. Templates validated as compatible (plan, spec, tasks). Sync Impact Report prepended to constitution file.

## Outcome

- ✅ Impact: MAJOR version bump (1.0.0 → 2.0.0); 15 principles codified for Phase II + III
- 🧪 Tests: N/A (governance document, no code tests)
- 📁 Files: .specify/memory/constitution.md (overwritten)
- 🔁 Next prompts: /sp.specify for next feature spec, /sp.adr if architectural decisions need recording
- 🧠 Reflection: User provided comprehensive 15-principle constitution covering full agent stack; existing 5-principle structure fully absorbed into expanded framework

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): Manual validation PASS - no unresolved placeholders, version matches report, dates ISO format
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
