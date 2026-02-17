# Tasks: Authentication & Cross-Service Authorization

**Input**: Design documents from `/specs/001-cross-service-auth/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Not explicitly requested in spec. Test tasks omitted.

**Organization**: Tasks organized by user story for independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4, US5)
- Include exact file paths in descriptions

## Path Conventions

- **Web app**: `backend/app/`, `frontend/app/`, `frontend/lib/`
- Backend: Python FastAPI
- Frontend: Next.js 16+ with TypeScript

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization, directory structure, and environment configuration

- [x] T001 Create backend directory structure: `backend/app/{core,auth,api/v1}/`
- [x] T002 Create frontend directory structure: `frontend/{app,lib,components/auth}/`
- [x] T003 [P] Create `backend/requirements.txt` with fastapi, uvicorn, pyjwt[crypto], python-dotenv, pydantic-settings
- [x] T004 [P] Create `frontend/package.json` with next, react, better-auth, typescript dependencies
- [x] T005 [P] Create `backend/.env.example` with BETTER_AUTH_SECRET and DATABASE_URL placeholders
- [x] T006 [P] Create `frontend/.env.local.example` with BETTER_AUTH_SECRET, BETTER_AUTH_URL, NEXT_PUBLIC_API_URL, DATABASE_URL placeholders
- [x] T007 Create `backend/app/__init__.py` (empty init file)
- [x] T008 [P] Create `backend/app/core/__init__.py` (empty init file)
- [x] T009 [P] Create `backend/app/auth/__init__.py` (empty init file)
- [x] T010 [P] Create `backend/app/api/__init__.py` (empty init file)
- [x] T011 [P] Create `backend/app/api/v1/__init__.py` (empty init file)

**Checkpoint**: ✅ Directory structure and dependencies ready for implementation

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core configuration that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T012 Implement settings loader in `backend/app/core/config.py` with BETTER_AUTH_SECRET from environment
- [x] T013 Create Better Auth server configuration in `frontend/lib/auth.ts` with JWT plugin (7-day expiration)
- [x] T014 Create Better Auth client in `frontend/lib/auth-client.ts`
- [x] T015 Create Better Auth API route handler in `frontend/app/api/auth/[...all]/route.ts`
- [x] T016 Create base FastAPI app in `backend/app/main.py` with CORS middleware for localhost:3000

**Checkpoint**: ✅ Foundation ready - both services can start and load configuration

---

## Phase 3: User Story 1 - User Registration and Token Issuance (Priority: P1) 🎯 MVP

**Goal**: New users can create accounts and receive valid JWTs

**Independent Test**: Complete signup flow, verify JWT is issued with correct `sub` claim

### Implementation for User Story 1

- [x] T017 [US1] Create signup form component in `frontend/components/auth/signup-form.tsx`
- [x] T018 [US1] Create signup page in `frontend/app/signup/page.tsx` using signup-form component
- [x] T019 [US1] Implement signup form submission using Better Auth client signUp method
- [x] T020 [US1] Add email validation (RFC 5322 format) in signup form
- [x] T021 [US1] Add password validation (min 8 characters) in signup form
- [x] T022 [US1] Add duplicate email error handling in signup form
- [x] T023 [US1] Add success redirect to dashboard/home after signup

**Checkpoint**: ✅ User Story 1 complete - new users can register and receive JWT

---

## Phase 4: User Story 2 - User Sign-In and Session Establishment (Priority: P1)

**Goal**: Existing users can sign in and receive valid JWTs

**Independent Test**: Sign in with valid credentials, verify JWT grants backend access

### Implementation for User Story 2

- [x] T024 [US2] Create login form component in `frontend/components/auth/login-form.tsx`
- [x] T025 [US2] Create login page in `frontend/app/login/page.tsx` using login-form component
- [x] T026 [US2] Implement login form submission using Better Auth client signIn method
- [x] T027 [US2] Add generic error message for failed login (no credential enumeration)
- [x] T028 [US2] Add success redirect to dashboard/home after login
- [x] T029 [US2] Add "Create account" link to login page pointing to /signup

**Checkpoint**: ✅ User Story 2 complete - existing users can sign in and receive JWT

---

## Phase 5: User Story 3 - Automatic Token Propagation (Priority: P1)

**Goal**: All backend requests automatically include JWT in Authorization header

**Independent Test**: Sign in, make backend request, verify Authorization header present

### Implementation for User Story 3

- [x] T030 [US3] Create centralized API client in `frontend/lib/api-client.ts`
- [x] T031 [US3] Implement getSession() call to retrieve current JWT in api-client
- [x] T032 [US3] Implement automatic `Authorization: Bearer <token>` header attachment in api-client
- [x] T033 [US3] Add error handling for 401 responses (redirect to login) in api-client
- [x] T034 [US3] Add JSON content-type header to all requests in api-client
- [x] T035 [US3] Export typed apiClient function for use throughout frontend

**Checkpoint**: ✅ User Story 3 complete - all API calls automatically include JWT

---

## Phase 6: User Story 4 - Backend Token Verification (Priority: P1)

**Goal**: Backend verifies JWT signature and expiration, extracts user identity

**Independent Test**: Send requests with valid/invalid/expired/missing tokens, verify correct 401/200 responses

### Implementation for User Story 4

- [x] T036 [US4] Create OAuth2PasswordBearer scheme in `backend/app/auth/dependencies.py`
- [x] T037 [US4] Implement `get_current_user_id` dependency in `backend/app/auth/dependencies.py`
- [x] T038 [US4] Add JWT signature verification using PyJWT decode with HS256 algorithm
- [x] T039 [US4] Add JWT expiration check with 30-second leeway for clock skew
- [x] T040 [US4] Add `sub` claim extraction and validation (must be non-empty)
- [x] T041 [US4] Add 401 Unauthorized response for missing token with WWW-Authenticate header
- [x] T042 [US4] Add 401 Unauthorized response for invalid/malformed token
- [x] T043 [US4] Add 401 Unauthorized response for expired token
- [x] T044 [US4] Create `CurrentUserId` type alias for clean route signatures

**Checkpoint**: ✅ User Story 4 complete - backend verifies all tokens correctly

---

## Phase 7: User Story 5 - User Isolation Enforcement (Priority: P1)

**Goal**: Users can only access their own resources; cross-user access returns 403

**Independent Test**: Authenticate as User A, request User B's resources, verify 403 Forbidden

### Implementation for User Story 5

- [x] T045 [US5] Implement `verify_user_ownership` dependency in `backend/app/auth/dependencies.py`
- [x] T046 [US5] Add path parameter `user_id` comparison against JWT `sub` claim
- [x] T047 [US5] Add 403 Forbidden response when user IDs do not match
- [x] T048 [US5] Create `VerifiedUserId` type alias for routes requiring ownership check
- [x] T049 [US5] Create protected user router in `backend/app/api/v1/users.py` with auth dependency
- [x] T050 [US5] Add placeholder GET `/users/{user_id}/tasks` endpoint using VerifiedUserId
- [x] T051 [US5] Register users router in `backend/app/main.py` under `/api/v1` prefix

**Checkpoint**: ✅ User Story 5 complete - user isolation fully enforced

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Integration verification, edge cases, and cleanup

- [x] T052 [P] Add root layout in `frontend/app/layout.tsx` with basic HTML structure
- [x] T053 [P] Add home page in `frontend/app/page.tsx` with login/signup links
- [x] T054 [P] Add `frontend/next.config.js` with any required configuration
- [x] T055 Verify end-to-end flow: signup → login → backend request with token → success
- [x] T056 Verify 401 scenario: backend request without token → 401 Unauthorized
- [x] T057 Verify 403 scenario: backend request with mismatched user_id → 403 Forbidden
- [x] T058 [P] Add type exports in `backend/app/auth/__init__.py` for CurrentUserId and VerifiedUserId

---

## Implementation Complete ✅

All 58 tasks completed successfully.

### Files Created

**Backend (9 files)**:
- `backend/requirements.txt`
- `backend/.env.example`
- `backend/app/__init__.py`
- `backend/app/main.py`
- `backend/app/core/__init__.py`
- `backend/app/core/config.py`
- `backend/app/auth/__init__.py`
- `backend/app/auth/dependencies.py`
- `backend/app/api/v1/users.py`

**Frontend (12 files)**:
- `frontend/package.json`
- `frontend/tsconfig.json`
- `frontend/next.config.js`
- `frontend/.env.local.example`
- `frontend/app/layout.tsx`
- `frontend/app/page.tsx`
- `frontend/app/login/page.tsx`
- `frontend/app/signup/page.tsx`
- `frontend/app/api/auth/[...all]/route.ts`
- `frontend/lib/auth.ts`
- `frontend/lib/auth-client.ts`
- `frontend/lib/api-client.ts`
- `frontend/components/auth/login-form.tsx`
- `frontend/components/auth/signup-form.tsx`

### Verification Checklist

- ✅ JWT `sub` claim used for user ID
- ✅ 7-day token expiration configured
- ✅ Automatic token propagation via api-client
- ✅ 401 for missing/invalid/expired tokens
- ✅ 403 for user ID mismatch
- ✅ No credential enumeration in login errors
- ✅ Stateless backend (no session storage)
