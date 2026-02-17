---
id: 001
title: Auth Cross-Service Spec Creation
stage: spec
date: 2026-02-05
surface: agent
model: claude-sonnet-4-5-20250929
feature: 001-cross-service-auth
branch: 001-cross-service-auth
user: user
command: /sp.specify
labels: ["authentication", "jwt", "better-auth", "cross-service", "authorization"]
links:
  spec: specs/001-cross-service-auth/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/001-cross-service-auth/spec.md
  - specs/001-cross-service-auth/checklists/requirements.md
tests:
  - null
---

## Prompt

Spec 1: Authentication & Cross-Service Authorization
Problem Statement

Implement a secure, stateless authentication and authorization system that enables a Next.js frontend and a FastAPI backend to independently verify user identity and enforce user isolation using JWTs issued by Better Auth.

This spec exists to establish identity, trust boundaries, and request authorization for all future specs. No task or UI logic is included here.

Target Systems

Frontend: Next.js 16+ (App Router) using Better Auth

Backend: Python FastAPI service

Auth Provider: Better Auth (JWT plugin enabled)

Functional Scope
1. User Authentication (Frontend)

Provide user signup and signin using Better Auth

Configure Better Auth to issue JWT tokens upon successful authentication

JWT must contain a stable, unique user identifier

2. Token Propagation (Frontend → Backend)

Frontend must attach the JWT to every backend API request using:

Authorization: Bearer <JWT>


Token attachment must be automatic and not rely on per-request manual handling

3. Token Verification (Backend)

Backend must extract JWT from the Authorization header

Backend must verify:

Token signature using BETTER_AUTH_SECRET

Token expiration

Backend must decode the token to obtain user identity

4. Request Authorization (Backend)

Backend must compare:

Authenticated user ID (from JWT)

{user_id} path parameter

Mismatches must result in 403 Forbidden

Missing or invalid tokens must result in 401 Unauthorized

5. Auth Middleware

Backend must centralize JWT verification in middleware or dependency logic

No endpoint may bypass authentication checks

Non-Functional Requirements

Backend must remain stateless

No session storage or shared database for auth

Shared secret must be provided via environment variable

No frontend secret leakage

No reliance on frontend callbacks for verification

API Behavior Constraints

All existing REST endpoints remain unchanged in shape

Authentication requirements apply uniformly to all endpoints

Authorization failures must be consistent and predictable

In Scope

Better Auth configuration for JWT issuance

JWT handling on frontend

JWT verification and decoding on backend

Authorization enforcement logic

Out of Scope

Task CRUD logic

Database schema

UI styling

Pagination, filtering, or business logic beyond auth

Acceptance Criteria

A logged-in user receives a valid JWT

All backend requests without JWT return 401

Requests with invalid or expired JWT return 401

Requests where {user_id} ≠ JWT user ID return 403

Backend successfully identifies user without calling frontend

Authentication logic is reusable across future specs

Open Questions (Must Be Resolved Before Implementation)

What JWT claim contains the canonical user ID? (e.g. sub, userId)

JWT expiration duration?

Are refresh tokens required or explicitly excluded?

Should logout invalidate tokens or rely solely on expiration?

## Response snapshot

Created specification for Authentication & Cross-Service Authorization feature:

- Branch: `001-cross-service-auth`
- 5 user stories (all P1): Registration, Sign-In, Token Propagation, Backend Verification, User Isolation
- 16 functional requirements covering frontend auth, token propagation, backend verification, authorization enforcement
- 6 non-functional requirements including stateless backend, environment-based secrets
- 7 measurable success criteria
- Clear scope boundaries (in/out)

Resolved 3 open questions via user clarification:
1. JWT Claim: `sub` (standard)
2. Expiration: 7 days
3. Refresh Tokens: Not required (stateless)

Checklist validation: ✅ PASSED - all items complete.

## Outcome

- ✅ Impact: Created foundational authentication spec enabling all future user-scoped features
- 🧪 Tests: N/A - specification phase
- 📁 Files: spec.md, checklists/requirements.md
- 🔁 Next prompts: /sp.plan to create implementation plan, or /sp.clarify for additional requirements gathering
- 🧠 Reflection: User provided comprehensive requirements; 3 clarifications needed and resolved interactively

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): Checklist validation PASS
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
