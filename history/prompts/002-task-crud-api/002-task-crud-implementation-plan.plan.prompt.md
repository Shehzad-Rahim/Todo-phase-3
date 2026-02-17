---
id: 002
title: Task CRUD Implementation Plan Creation
stage: plan
date: 2026-02-05
surface: agent
model: claude-sonnet-4-5-20250929
feature: 002-task-crud-api
branch: 002-task-crud-api
user: user
command: /sp.plan
labels: ["backend", "crud", "tasks", "sqlmodel", "postgresql", "implementation-plan"]
links:
  spec: specs/002-task-crud-api/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/002-task-crud-api/plan.md
  - specs/002-task-crud-api/research.md
  - specs/002-task-crud-api/data-model.md
  - specs/002-task-crud-api/quickstart.md
  - specs/002-task-crud-api/contracts/task-api.yaml
tests:
  - null
---

## Prompt

# /sp.plan — Spec 2: Backend Task Management API

## Objective
Implement a secure, user-scoped task management REST API using FastAPI, SQLModel, and Neon PostgreSQL, fully aligned with the authentication layer defined in Spec 1.

---

## Phase 1: Data Model Design
- Define SQLModel `Task` schema
- Fields:
  - `id` (primary key)
  - `user_id` (indexed, from JWT `sub`)
  - `title` (max 255 chars, required)
  - `is_completed` (boolean, default false)
  - `created_at`
  - `updated_at`

**Done when**
- Schema enforces ownership and constraints
- Migrations/schema creation validated

---

## Phase 2: Database Integration
- Configure Neon PostgreSQL connection
- Integrate SQLModel session handling
- Ensure per-request session lifecycle

**Done when**
- Tasks persist correctly
- No cross-user data leakage at query level

---

## Phase 3: API Endpoint Implementation
Implement endpoints:
- `GET /api/{user_id}/tasks`
- `POST /api/{user_id}/tasks`
- `GET /api/{user_id}/tasks/{id}`
- `PUT /api/{user_id}/tasks/{id}` (partial updates)
- `DELETE /api/{user_id}/tasks/{id}`
- `PATCH /api/{user_id}/tasks/{id}/complete`

Rules:
- All queries scoped by authenticated user
- Task creation always binds to JWT user ID

**Done when**
- CRUD and toggle operations function correctly
- Ownership enforced on every operation

---

## Phase 4: Error Handling & Validation
- Validate input constraints (title length)
- Enforce:
  - 401 → missing/invalid JWT
  - 403 → user mismatch
  - 404 → task not found for user

**Done when**
- Errors are consistent and predictable
- No internal exceptions leak to clients

---

## Phase 5: Integration & Validation
Test scenarios:
- User can manage own tasks
- User cannot access others' tasks
- Completion toggle updates state correctly
- Database reflects all operations accurately

**Done when**
- All acceptance criteria from Spec 2 are met
- API is stable and spec-compliant

---

## Completion Criteria
- Backend task API is complete
- Fully reusable auth dependency from Spec 1
- Ready for frontend integration (Spec 3)

## Response snapshot

Created implementation plan for Backend Task Management API (Spec 2):

**Artifacts Generated**:
1. `plan.md` - Complete implementation plan with 6 phases
2. `research.md` - Technology research (SQLModel, Neon PostgreSQL, session management)
3. `data-model.md` - Task entity definition with validation rules
4. `quickstart.md` - Setup guide with code examples
5. `contracts/task-api.yaml` - OpenAPI contract for 6 task endpoints

**Key Technical Decisions**:
- SQLModel with NullPool for Neon serverless
- UUID primary keys for tasks
- TaskService pattern for business logic encapsulation
- Partial updates via Pydantic `exclude_unset=True`
- Per-request session via FastAPI dependency injection

**Constitution Check**: ✅ All 5 principles verified
- User Isolation: All queries filtered by user_id
- Stateless Auth: Reuses Spec 1 JWT verification
- Single Source of Truth: user_id from JWT sub claim
- API Stability: New endpoints, no changes to existing
- Spec-First: Implementation follows approved spec

**Project Structure**: Extends Spec 1 backend with models/, services/, and database modules.

## Outcome

- ✅ Impact: Created comprehensive implementation plan for task CRUD API
- 🧪 Tests: Test scenarios defined in Phase 6
- 📁 Files: plan.md, research.md, data-model.md, quickstart.md, contracts/task-api.yaml
- 🔁 Next prompts: /sp.tasks to generate implementation tasks
- 🧠 Reflection: Plan builds on Spec 1 auth; all constitution gates passed

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): Constitution Check PASS (5/5 principles)
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
