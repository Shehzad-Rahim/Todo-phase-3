---
id: 002
title: Auth Implementation Plan Creation
stage: plan
date: 2026-02-05
surface: agent
model: claude-sonnet-4-5-20250929
feature: 001-cross-service-auth
branch: 001-cross-service-auth
user: user
command: /sp.plan
labels: ["authentication", "jwt", "better-auth", "fastapi", "implementation-plan"]
links:
  spec: specs/001-cross-service-auth/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/001-cross-service-auth/plan.md
  - specs/001-cross-service-auth/research.md
  - specs/001-cross-service-auth/data-model.md
  - specs/001-cross-service-auth/quickstart.md
  - specs/001-cross-service-auth/contracts/auth-api.yaml
tests:
  - null
---

## Prompt

# /sp.plan — Spec 1: Authentication & Cross-Service Authorization

## Objective
Implement a stateless authentication and authorization layer using JWTs issued by Better Auth, enabling secure communication between a Next.js frontend and a FastAPI backend.

---

## Phase 1: Auth Contract & Setup
- Use JWT `sub` claim as canonical user ID
- Token expiration: **7 days**
- No refresh tokens
- Shared secret via `BETTER_AUTH_SECRET` env variable

**Done when**
- JWT structure and expectations are documented and agreed

---

## Phase 2: Frontend (Next.js)
- Configure Better Auth with JWT plugin
- Ensure JWT includes `sub` and `exp`
- Centralize API client
- Automatically attach `Authorization: Bearer <JWT>` to all requests
- Protect authenticated routes

**Done when**
- Logged-in users receive JWT
- All API calls include JWT
- Unauthenticated users are blocked

---

## Phase 3: Backend (FastAPI)
- Implement JWT verification dependency/middleware
- Verify signature and expiration
- Extract `sub` from token
- Compare `sub` with `{user_id}` route param
- Enforce:
  - 401 for missing/invalid token
  - 403 for user mismatch

**Done when**
- No route bypasses auth
- Backend derives identity only from JWT

---

## Phase 4: Integration Validation
Test scenarios:
- Valid JWT + matching user → success
- Missing or invalid JWT → 401
- Valid JWT + mismatched user → 403

**Done when**
- All scenarios behave as specified
- Backend remains fully stateless

---

## Completion Criteria
- Auth works end-to-end
- User isolation enforced
- JWT verification is reusable for future specs

## Response snapshot

Created implementation plan for Authentication & Cross-Service Authorization:

**Artifacts Generated**:
1. `plan.md` - Complete implementation plan with 4 phases
2. `research.md` - Technology research (Better Auth JWT, PyJWT, FastAPI patterns)
3. `data-model.md` - Entity definitions (User, JWT Token, Authorization Header)
4. `quickstart.md` - Setup guide with code examples
5. `contracts/auth-api.yaml` - OpenAPI contract for auth behavior

**Key Technical Decisions**:
- PyJWT library for backend JWT verification
- OAuth2PasswordBearer for token extraction
- `get_current_user_id` and `verify_user_ownership` dependencies
- Centralized API client with auto token attachment
- 30s leeway for clock skew tolerance

**Constitution Check**: ✅ All 5 principles verified
- User Isolation: `verify_user_ownership` enforces path/JWT match
- Stateless Auth: No session storage
- Single Source of Truth: Identity from JWT `sub` only
- API Stability: Auth adds headers, not body changes
- Spec-First: Implementation follows approved spec

**Project Structure**: Web application with separate frontend/ and backend/ directories.

## Outcome

- ✅ Impact: Created comprehensive implementation plan enabling task generation
- 🧪 Tests: Integration test scenarios defined in Phase 4
- 📁 Files: plan.md, research.md, data-model.md, quickstart.md, contracts/auth-api.yaml
- 🔁 Next prompts: /sp.tasks to generate implementation tasks
- 🧠 Reflection: Research agents provided solid technical foundation; constitution check passed all gates

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): Constitution Check PASS (5/5 principles)
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
