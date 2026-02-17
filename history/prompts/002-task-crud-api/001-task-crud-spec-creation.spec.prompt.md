---
id: 001
title: Task CRUD API Spec Creation
stage: spec
date: 2026-02-05
surface: agent
model: claude-sonnet-4-5-20250929
feature: 002-task-crud-api
branch: 002-task-crud-api
user: user
command: /sp.specify
labels: ["backend", "crud", "tasks", "api", "sqlmodel", "postgresql"]
links:
  spec: specs/002-task-crud-api/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/002-task-crud-api/spec.md
  - specs/002-task-crud-api/checklists/requirements.md
tests:
  - null
---

## Prompt

# /sp.specify — Spec 2: Backend Task Management API

## Problem Statement
Implement a RESTful backend service that allows authenticated users to create, read, update, delete, and complete todo tasks, while strictly enforcing user ownership using the authentication system defined in Spec 1.

This spec focuses **only on task-related backend behavior**. Authentication is assumed to be already implemented and reusable.

---

## Target System
- Backend: **Python FastAPI**
- ORM: **SQLModel**
- Database: **Neon Serverless PostgreSQL**

---

## Functional Scope

### 1. Task Model
Each task MUST:
- Belong to exactly one user (user ID from JWT `sub`)
- Support completion state

Minimum required fields:
- `id` (unique identifier)
- `user_id`
- `title`
- `is_completed`
- `created_at`
- `updated_at`

---

### 2. API Endpoints

| Method | Endpoint | Description |
|------|--------|------------|
| GET | `/api/{user_id}/tasks` | List all tasks for user |
| POST | `/api/{user_id}/tasks` | Create a new task |
| GET | `/api/{user_id}/tasks/{id}` | Get task details |
| PUT | `/api/{user_id}/tasks/{id}` | Update a task |
| DELETE | `/api/{user_id}/tasks/{id}` | Delete a task |
| PATCH | `/api/{user_id}/tasks/{id}/complete` | Toggle completion |

---

### 3. Authorization Rules
- All endpoints require valid JWT (Spec 1)
- `{user_id}` path param MUST match JWT `sub`
- All database queries MUST be scoped by authenticated user ID
- Cross-user access attempts MUST return **403 Forbidden**

---

### 4. Task Operations
- Create: task is always created under authenticated user
- Read: user can only read their own tasks
- Update: user can only update their own tasks
- Delete: user can only delete their own tasks
- Complete: toggles `is_completed` state

---

## Non-Functional Requirements
- Backend must remain stateless
- No business logic in authentication layer
- Use SQLModel for schema and queries
- Use Neon PostgreSQL for persistence
- Predictable error responses

---

## Error Handling
- 401 Unauthorized → missing/invalid JWT
- 403 Forbidden → user ID mismatch or cross-user access
- 404 Not Found → task does not exist for that user

---

## In Scope
- Task database schema
- CRUD API logic
- Ownership enforcement
- Completion toggle behavior

## Out of Scope
- Frontend UI
- Authentication implementation
- Pagination, search, or filtering
- Soft deletes or task history

---

## Acceptance Criteria
- Authenticated users can manage their own tasks
- Users cannot access or modify other users' tasks
- All endpoints behave according to contract
- Data persists correctly in PostgreSQL
- API is fully compatible with Spec 1 auth layer

---

## Open Questions (Must Be Resolved Before Implementation)
1. Is `title` required or optional?
2. Is there a maximum title length?
3. Should updates allow partial updates or require full replacement?

## Response snapshot

Created specification for Backend Task Management API (Spec 2):

- Branch: `002-task-crud-api`
- 6 user stories: Create Task (P1), View All Tasks (P1), View Single Task (P2), Update Task (P2), Delete Task (P2), Toggle Complete (P1)
- 24 functional requirements covering task model, CRUD operations, authorization
- 4 non-functional requirements for stateless backend and data persistence
- 6 measurable success criteria
- Clear scope boundaries and dependency on Spec 1 auth

Resolved 2 open questions via user clarification:
1. Maximum title length: 255 characters
2. Update strategy: Partial updates (only changed fields required)

Checklist validation: ✅ PASSED - all items complete.

## Outcome

- ✅ Impact: Created backend task management spec building on Spec 1 auth
- 🧪 Tests: N/A - specification phase
- 📁 Files: spec.md, checklists/requirements.md
- 🔁 Next prompts: /sp.plan to create implementation plan
- 🧠 Reflection: User provided comprehensive requirements; 2 clarifications needed and resolved

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): Checklist validation PASS
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
