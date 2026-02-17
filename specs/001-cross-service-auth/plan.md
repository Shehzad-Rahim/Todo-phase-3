# Implementation Plan: Authentication & Cross-Service Authorization

**Branch**: `001-cross-service-auth` | **Date**: 2026-02-05 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-cross-service-auth/spec.md`

## Summary

Implement a stateless authentication and authorization layer using JWTs issued by Better Auth, enabling secure communication between a Next.js frontend and a FastAPI backend. The system enforces user isolation by validating JWT `sub` claims against URL path parameters on every request.

**Key Decisions**:
- JWT `sub` claim contains user ID
- Token expiration: 7 days
- No refresh tokens (stateless)
- PyJWT for backend verification
- Centralized API client for automatic token propagation

## Technical Context

**Language/Version**: TypeScript 5.x (Frontend), Python 3.11+ (Backend)
**Primary Dependencies**: Next.js 16+, Better Auth, FastAPI, PyJWT
**Storage**: Neon Serverless PostgreSQL (for user accounts via Better Auth)
**Testing**: Jest (Frontend), pytest (Backend)
**Target Platform**: Web application (browser + Linux server)
**Project Type**: Web application (separate frontend + backend)
**Performance Goals**: Token verification < 50ms latency
**Constraints**: Stateless backend, no session storage
**Scale/Scope**: Single-tenant per user, user isolation enforced

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Verification |
|-----------|--------|--------------|
| I. User Isolation | ✅ PASS | `verify_user_ownership` dependency compares JWT `sub` with path `{user_id}`, returns 403 on mismatch |
| II. Stateless Authentication | ✅ PASS | No session storage; all auth state derived from JWT tokens |
| III. Single Source of Truth for Identity | ✅ PASS | Identity derived only from verified JWT `sub` claim; path params validated against it |
| IV. API Contract Stability | ✅ PASS | Auth adds `Authorization` header only; endpoint shapes unchanged |
| V. Spec-First Development | ✅ PASS | Implementation follows approved spec.md |

**Technology Compliance**:
| Constraint | Constitution | Plan | Status |
|------------|--------------|------|--------|
| Frontend Framework | Next.js 16+ | Next.js 16+ | ✅ |
| Frontend Language | TypeScript | TypeScript | ✅ |
| Frontend Auth | Better Auth | Better Auth | ✅ |
| Backend Framework | FastAPI | FastAPI | ✅ |
| Backend ORM | SQLModel | N/A (auth only) | ✅ |
| Database | Neon PostgreSQL | Neon PostgreSQL | ✅ |
| Token Format | JWT | JWT | ✅ |
| Secret Management | Environment variable | `BETTER_AUTH_SECRET` env var | ✅ |

## Project Structure

### Documentation (this feature)

```text
specs/001-cross-service-auth/
├── spec.md              # Feature specification
├── plan.md              # This file
├── research.md          # Technology research findings
├── data-model.md        # Entity definitions
├── quickstart.md        # Setup and verification guide
├── contracts/
│   └── auth-api.yaml    # OpenAPI contract for auth behavior
└── checklists/
    └── requirements.md  # Spec quality checklist
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app entry point
│   ├── core/
│   │   ├── __init__.py
│   │   └── config.py              # Settings with BETTER_AUTH_SECRET
│   ├── auth/
│   │   ├── __init__.py
│   │   └── dependencies.py        # JWT verification, user ownership
│   └── api/
│       └── v1/
│           ├── __init__.py
│           └── users.py           # Protected routes under /users/{user_id}
├── tests/
│   ├── conftest.py
│   └── test_auth.py               # Auth verification tests
├── requirements.txt
└── .env.example

frontend/
├── app/
│   ├── layout.tsx
│   ├── page.tsx
│   ├── login/
│   │   └── page.tsx               # Login page
│   ├── signup/
│   │   └── page.tsx               # Signup page
│   └── api/
│       └── auth/
│           └── [...all]/
│               └── route.ts       # Better Auth API handler
├── lib/
│   ├── auth.ts                    # Better Auth server config
│   ├── auth-client.ts             # Better Auth client
│   └── api-client.ts              # API client with auto token attachment
├── components/
│   └── auth/
│       ├── login-form.tsx
│       └── signup-form.tsx
├── tests/
│   └── auth.test.ts
├── package.json
├── .env.local.example
└── next.config.js
```

**Structure Decision**: Web application structure with separate `frontend/` and `backend/` directories per constitution Architecture Constraint #1 (Service Separation).

## Complexity Tracking

> No violations requiring justification. Design adheres to constitution constraints.

## Implementation Phases

### Phase 1: Auth Contract & Setup

**Objective**: Establish JWT structure and environment configuration.

**Tasks**:
1. Document JWT structure (sub, exp, iat claims)
2. Create `.env.example` files for both services
3. Generate shared secret for development

**Done when**:
- JWT structure documented in data-model.md ✅
- Environment variable templates created
- Both services can load `BETTER_AUTH_SECRET`

### Phase 2: Frontend (Next.js)

**Objective**: Configure Better Auth and implement automatic token propagation.

**Tasks**:
1. Install and configure Better Auth with JWT plugin
2. Create signup and signin pages
3. Create centralized API client with auto token attachment
4. Protect authenticated routes

**Done when**:
- User can register and receive JWT
- User can sign in and receive JWT
- All API calls include `Authorization: Bearer <token>`
- Unauthenticated users redirected to login

### Phase 3: Backend (FastAPI)

**Objective**: Implement JWT verification and user isolation enforcement.

**Tasks**:
1. Install PyJWT and configure settings
2. Create `get_current_user_id` dependency
3. Create `verify_user_ownership` dependency
4. Apply auth dependency to user router
5. Implement error responses (401, 403)

**Done when**:
- Missing/invalid tokens return 401
- User ID mismatch returns 403
- Valid tokens with matching user proceed
- No route bypasses authentication

### Phase 4: Integration Validation

**Objective**: Verify end-to-end authentication flow.

**Test Scenarios**:
| Scenario | Expected |
|----------|----------|
| Valid JWT + matching user_id | 200 Success |
| No Authorization header | 401 Unauthorized |
| Malformed token | 401 Unauthorized |
| Expired token | 401 Unauthorized |
| Valid JWT + different user_id | 403 Forbidden |

**Done when**:
- All test scenarios pass
- Backend remains stateless (verified)
- Frontend-backend integration works

## Risk Analysis

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Secret mismatch between services | Medium | High | Document in quickstart.md; add validation on startup |
| Clock skew causes false expiration | Low | Medium | Configure 30s leeway in JWT decode |
| Token storage vulnerability (XSS) | Low | High | Better Auth uses httpOnly cookies by default |

## Dependencies

- Better Auth library must support JWT plugin (verified)
- PyJWT library available (verified)
- Neon PostgreSQL for user storage (constitution requirement)

## Next Steps

After this plan is approved:
1. Run `/sp.tasks` to generate implementation tasks
2. Execute tasks in phase order
3. Run integration tests per Phase 4
