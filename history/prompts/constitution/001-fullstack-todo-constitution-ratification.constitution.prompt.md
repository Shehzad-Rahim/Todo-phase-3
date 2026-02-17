---
id: 001
title: Fullstack Todo Constitution Ratification
stage: constitution
date: 2026-02-05
surface: agent
model: claude-sonnet-4-5-20250929
feature: none
branch: master
user: user
command: /sp.constitution
labels: ["constitution", "governance", "initial-setup", "fullstack", "todo-app"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - .specify/memory/constitution.md
tests:
  - null
---

## Prompt

Define the non-negotiable principles, constraints, standards, and success criteria governing the fullstack Todo application across frontend, backend, and authentication layers.

This constitution applies unchanged throughout the project lifecycle.

1. Non-Negotiable Principles
1.1 User Isolation

A user must only access their own tasks.

Task ownership must be enforced on every request, without exception.

1.2 Stateless Authentication

The backend must not maintain user sessions.

Authentication must rely exclusively on JWT verification.

1.3 Single Source of Truth for Identity

User identity is derived only from the verified JWT payload.

URL path parameters must be validated against JWT claims.

1.4 API Contract Stability

Defined REST endpoints must not change across specs.

Authentication must not alter endpoint shapes.

1.5 Spec-First Development

No implementation work occurs without an approved spec.

Specs must be sufficient for independent AI agents to generate correct code.

2. Technology Standards (Hard Constraints)
Frontend

Framework: Next.js 16+ (App Router)

Language: TypeScript

Authentication: Better Auth

No backend logic or database access

Backend

Framework: Python FastAPI

ORM: SQLModel

Database: Neon Serverless PostgreSQL

Stateless REST API

Authentication

Provider: Better Auth

Token format: JWT

Shared secret via environment variable: BETTER_AUTH_SECRET

3. Architecture Constraints

Frontend and backend are separate services

Communication occurs only via HTTP REST

Backend never calls frontend

Frontend never accesses database

Secrets are injected via environment variables only

4. Security Requirements

Every API endpoint requires a valid JWT

Requests without JWT return 401 Unauthorized

Cross-user access attempts return 403 Forbidden

JWT expiration must be enforced

No hardcoded secrets in source code

5. Data Integrity Rules

Every task record must be associated with exactly one user

All database queries must be scoped by authenticated user ID

Backend must reject mismatched user IDs between token and route

6. Quality Standards
Code Quality

Clear separation of concerns

Predictable error handling

No unused endpoints or logic

Spec Quality

Requirements must be testable

In-scope and out-of-scope must be explicit

Acceptance criteria must be verifiable

7. Explicit Non-Goals

No role-based access control

No collaborative or shared tasks

No real-time updates

No offline-first support

No background jobs or queues

8. Success Criteria (Project-Level)

The project is considered successful when:

All task operations are user-isolated

Authentication works across frontend and backend independently

Backend remains stateless

API behavior matches specs exactly

Specs can drive code generation without clarification

9. Constitution Stability Rule

This constitution must not change unless explicitly renegotiated.

All /sp.specify, /sp.plan, /sp.task, documents must conform to it.

## Response snapshot

Created constitution v1.0.0 for Fullstack Todo Application with:
- 5 Core Principles: User Isolation, Stateless Authentication, Single Source of Truth for Identity, API Contract Stability, Spec-First Development
- Technology Standards: Next.js 16+/TypeScript frontend, Python FastAPI/SQLModel backend, Neon PostgreSQL database, Better Auth with JWT
- Architecture Constraints: Separate services, HTTP REST only, unidirectional calls, environment-based secrets
- Security Requirements: JWT on all endpoints, 401/403 error handling, no hardcoded secrets
- Data Integrity Rules: User-scoped queries, ID validation
- Quality Standards for code and specs
- Explicit Non-Goals: No RBAC, shared tasks, real-time, offline, background jobs
- Success Criteria checklist
- Governance with amendment process and semantic versioning

## Outcome

- ✅ Impact: Established foundational governance document for fullstack todo project
- 🧪 Tests: N/A - governance document
- 📁 Files: .specify/memory/constitution.md (created/updated)
- 🔁 Next prompts: /sp.specify to create feature specs that conform to this constitution
- 🧠 Reflection: User provided comprehensive requirements; adapted 6-principle template to 5 core principles plus 4 supporting sections

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): N/A
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
