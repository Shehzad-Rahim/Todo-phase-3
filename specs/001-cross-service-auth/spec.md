# Feature Specification: Authentication & Cross-Service Authorization

**Feature Branch**: `001-cross-service-auth`
**Created**: 2026-02-05
**Status**: Ready
**Input**: Secure, stateless authentication system enabling Next.js frontend and FastAPI backend to independently verify user identity using JWTs issued by Better Auth.

## Problem Statement

Implement a secure, stateless authentication and authorization system that enables a Next.js frontend and a FastAPI backend to independently verify user identity and enforce user isolation using JWTs issued by Better Auth.

This spec establishes identity, trust boundaries, and request authorization for all future specs. No task or UI logic is included here.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - User Registration and Token Issuance (Priority: P1)

A new user visits the application and creates an account. Upon successful registration, they receive credentials that allow them to access protected resources across the system.

**Why this priority**: Without user registration and token issuance, no other authentication flows can function. This is the foundational capability.

**Independent Test**: Can be tested by completing the signup flow and verifying a valid token is issued that can be used for backend requests.

**Acceptance Scenarios**:

1. **Given** a visitor with no account, **When** they provide valid email and password, **Then** an account is created and they receive a valid authentication token.
2. **Given** a visitor attempting signup, **When** they provide an email already in use, **Then** registration fails with an appropriate error message.
3. **Given** a visitor attempting signup, **When** they provide invalid credentials (weak password, malformed email), **Then** registration fails with validation feedback.

---

### User Story 2 - User Sign-In and Session Establishment (Priority: P1)

An existing user returns to the application and signs in with their credentials. Upon successful authentication, they receive a token that grants access to their protected resources.

**Why this priority**: Sign-in is equally critical to registration—users must authenticate to access any protected functionality.

**Independent Test**: Can be tested by signing in with valid credentials and verifying the returned token grants access to backend endpoints.

**Acceptance Scenarios**:

1. **Given** a registered user, **When** they provide correct email and password, **Then** they receive a valid authentication token.
2. **Given** a registered user, **When** they provide incorrect password, **Then** authentication fails with a generic error (no credential enumeration).
3. **Given** a non-existent email, **When** sign-in is attempted, **Then** authentication fails with the same generic error as incorrect password.

---

### User Story 3 - Automatic Token Propagation (Priority: P1)

A signed-in user interacts with the application. Every request to the backend automatically includes their authentication token without requiring manual intervention.

**Why this priority**: Manual token handling would create poor UX and potential security gaps. Automatic propagation is essential for usability.

**Independent Test**: Can be tested by signing in, then making any backend request and verifying the Authorization header is present.

**Acceptance Scenarios**:

1. **Given** a signed-in user, **When** they trigger any backend request, **Then** the request includes `Authorization: Bearer <token>` header automatically.
2. **Given** a signed-in user whose token has been stored, **When** they refresh the page, **Then** subsequent requests still include the valid token.

---

### User Story 4 - Backend Token Verification (Priority: P1)

The backend receives a request with an authentication token. It verifies the token's validity and extracts the user's identity without contacting any external service.

**Why this priority**: Backend verification is the core security gate. Without it, the system cannot enforce user isolation.

**Independent Test**: Can be tested by sending requests with valid/invalid/missing tokens and verifying correct accept/reject behavior.

**Acceptance Scenarios**:

1. **Given** a request with a valid, unexpired token, **When** the backend processes it, **Then** the request proceeds with user identity extracted.
2. **Given** a request with an expired token, **When** the backend processes it, **Then** the request is rejected with 401 Unauthorized.
3. **Given** a request with a malformed or tampered token, **When** the backend processes it, **Then** the request is rejected with 401 Unauthorized.
4. **Given** a request with no Authorization header, **When** the backend processes it, **Then** the request is rejected with 401 Unauthorized.

---

### User Story 5 - User Isolation Enforcement (Priority: P1)

A user attempts to access a resource. The system ensures they can only access resources belonging to their own user ID, rejecting any cross-user access attempts.

**Why this priority**: User isolation is a constitutional principle. Without enforcement, the entire security model fails.

**Independent Test**: Can be tested by authenticating as User A, then attempting to access User B's resources via URL manipulation.

**Acceptance Scenarios**:

1. **Given** User A authenticated and requesting `/users/{user_a_id}/tasks`, **When** the backend compares token user ID to path user ID, **Then** the request proceeds.
2. **Given** User A authenticated and requesting `/users/{user_b_id}/tasks`, **When** the backend compares token user ID to path user ID, **Then** the request is rejected with 403 Forbidden.
3. **Given** a valid token for User A, **When** they modify the URL to use User B's ID, **Then** access is denied regardless of valid authentication.

---

### Edge Cases

- What happens when a token is valid but the user account has been deleted? → Request returns 401 Unauthorized (user no longer exists).
- What happens when clock skew causes token expiration check to fail incorrectly? → Backend MUST use reasonable tolerance (configurable, default 30 seconds).
- What happens when the shared secret is rotated? → Tokens signed with old secret become invalid; users must re-authenticate.
- What happens when frontend loses stored token? → User is redirected to sign-in flow.

## Requirements *(mandatory)*

### Functional Requirements

**Frontend Authentication**
- **FR-001**: System MUST provide user signup with email and password via Better Auth.
- **FR-002**: System MUST provide user sign-in with email and password via Better Auth.
- **FR-003**: System MUST issue a JWT token upon successful authentication.
- **FR-004**: JWT MUST contain a stable, unique user identifier in the `sub` claim.
- **FR-005**: Frontend MUST store the issued token securely for subsequent requests.

**Token Propagation**
- **FR-006**: Frontend MUST automatically attach JWT to all backend requests using `Authorization: Bearer <token>` header.
- **FR-007**: Token attachment MUST NOT require per-request manual handling.

**Backend Verification**
- **FR-008**: Backend MUST extract JWT from the `Authorization` header.
- **FR-009**: Backend MUST verify token signature using the shared secret from `BETTER_AUTH_SECRET` environment variable.
- **FR-010**: Backend MUST verify token expiration and reject expired tokens.
- **FR-011**: Backend MUST decode the token to obtain user identity from the `sub` claim.

**Authorization Enforcement**
- **FR-012**: Backend MUST compare authenticated user ID (from JWT `sub` claim) against `{user_id}` path parameter.
- **FR-013**: Backend MUST return 403 Forbidden when user IDs do not match.
- **FR-014**: Backend MUST return 401 Unauthorized for missing, malformed, or invalid tokens.

**Auth Middleware**
- **FR-015**: Backend MUST centralize JWT verification in middleware or dependency injection.
- **FR-016**: No backend endpoint may bypass authentication checks.

### Non-Functional Requirements

- **NFR-001**: Backend MUST remain stateless—no session storage or shared database for auth state.
- **NFR-002**: Shared secret MUST be provided via environment variable only.
- **NFR-003**: Frontend MUST NOT expose secrets to client-side code.
- **NFR-004**: Backend MUST NOT rely on frontend callbacks for verification.
- **NFR-005**: JWT expiration MUST be set to 7 days.
- **NFR-006**: Authentication errors MUST NOT leak information about account existence (prevent enumeration).

### Key Entities

- **User**: Represents an authenticated account holder. Key attributes: unique identifier (used in JWT `sub` claim), email, hashed password.
- **JWT Token**: Bearer token containing user identity. Key attributes: `sub` (user ID), `exp` (expiration timestamp), `iat` (issued at).
- **Authorization Header**: HTTP header carrying the bearer token. Format: `Authorization: Bearer <token>`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of backend requests without a valid token return 401 Unauthorized.
- **SC-002**: 100% of cross-user access attempts return 403 Forbidden.
- **SC-003**: Users complete registration and receive a usable token in under 10 seconds.
- **SC-004**: Users complete sign-in and receive a usable token in under 5 seconds.
- **SC-005**: Token verification adds less than 50ms latency to request processing.
- **SC-006**: Authentication logic is reusable—new endpoints require zero auth code changes.
- **SC-007**: Backend verifies user identity without any external service calls.

## Scope

### In Scope

- Better Auth configuration for JWT issuance
- JWT handling on frontend (storage, automatic attachment)
- JWT verification and decoding on backend
- Authorization enforcement logic (user ID matching)
- Error responses for authentication/authorization failures
- Auth middleware/dependency for backend

### Out of Scope

- Task CRUD logic (covered in separate spec)
- Database schema for tasks
- UI styling and design
- Pagination, filtering, or business logic beyond auth
- Role-based access control
- Refresh token implementation (see Open Questions)
- Password reset flow
- Email verification

## Assumptions

- Better Auth JWT plugin uses standard JWT structure with `sub` claim for user ID.
- Frontend and backend share the same `BETTER_AUTH_SECRET` value via environment configuration.
- All backend endpoints follow the pattern `/users/{user_id}/...` for user-scoped resources.
- Clock synchronization between frontend and backend is within acceptable tolerance.

## Dependencies

- Better Auth library configured and available
- Environment variable management system in place
- Frontend-backend network connectivity established

## Resolved Questions

The following questions were clarified during specification:

1. **JWT Claim for User ID**: `sub` claim (JWT standard)
2. **JWT Expiration Duration**: 7 days
3. **Refresh Tokens**: Not required—users re-authenticate when tokens expire (maintains stateless architecture)
