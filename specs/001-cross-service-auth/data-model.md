# Data Model: Authentication & Cross-Service Authorization

**Feature**: 001-cross-service-auth
**Date**: 2026-02-05

## Overview

This feature introduces authentication entities for user identity and JWT tokens. No database tables are created for tasks (out of scope); only user identity entities are defined.

## Entities

### User (Frontend - Better Auth Managed)

Better Auth manages user storage internally. The following attributes are relevant for authentication:

| Attribute | Type | Description | Constraints |
|-----------|------|-------------|-------------|
| id | string (UUID) | Unique user identifier | Primary key, auto-generated |
| email | string | User's email address | Unique, required, valid email format |
| password | string | Hashed password | Required, min 8 characters |
| createdAt | datetime | Account creation timestamp | Auto-set |
| updatedAt | datetime | Last update timestamp | Auto-updated |

**Notes**:
- Better Auth handles password hashing internally
- `id` is used as the JWT `sub` claim
- Email uniqueness enforced at database level

### JWT Token (Runtime - Not Persisted)

JWTs are stateless and not stored in the database. Structure defined here for documentation.

| Claim | Type | Description | Example |
|-------|------|-------------|---------|
| sub | string | User ID (subject) | `"a1b2c3d4-e5f6-..."` |
| exp | number | Expiration timestamp (Unix) | `1707350400` |
| iat | number | Issued at timestamp (Unix) | `1706745600` |

**Token Lifecycle**:
- Issued: On successful signup or signin
- Valid for: 7 days from issuance
- Revocation: Not supported (stateless); relies on expiration

### Authorization Header (Runtime - Not Persisted)

| Component | Format | Example |
|-----------|--------|---------|
| Scheme | Bearer | `Bearer` |
| Token | JWT string | `eyJhbGciOiJIUzI1NiIs...` |
| Full Header | `Authorization: Bearer <token>` | `Authorization: Bearer eyJhbGciOiJIUzI1NiIs...` |

## Relationships

```
┌─────────────┐         ┌─────────────┐
│    User     │ ──1:N── │  JWT Token  │
│  (stored)   │  issues │ (stateless) │
└─────────────┘         └─────────────┘
                              │
                              │ attached to
                              ▼
                    ┌─────────────────────┐
                    │ Authorization Header │
                    │     (per request)    │
                    └─────────────────────┘
```

## Validation Rules

### User Registration
- Email must be valid format (RFC 5322)
- Email must not exist in system (unique constraint)
- Password must be minimum 8 characters
- Password must contain complexity requirements (Better Auth default)

### User Sign-In
- Email must exist in system
- Password must match stored hash
- Error messages must not reveal which field is incorrect (prevent enumeration)

### JWT Validation (Backend)
- Token must be present in Authorization header
- Token must have valid HS256 signature against `BETTER_AUTH_SECRET`
- Token `exp` claim must be in the future (with 30s leeway for clock skew)
- Token `sub` claim must be non-empty string

### User Isolation
- Path parameter `{user_id}` must match JWT `sub` claim exactly
- String comparison, case-sensitive
- No partial matches or pattern matching

## State Transitions

### User Authentication State

```
┌──────────────┐     signup      ┌────────────────┐
│ Unauthenticated│ ──────────────▶│  Authenticated │
└──────────────┘                 └────────────────┘
       ▲              signin           │
       │         ◀───────────────────  │
       │                               │
       │         token expired         │
       └───────────────────────────────┘
```

### Request Authorization State

```
┌─────────────┐    has token?     ┌──────────────┐
│   Request   │ ────────────────▶ │  Check Token │
└─────────────┘        no         └──────────────┘
       │                                │
       │                           valid?
       ▼                                │
┌─────────────┐                    yes  │  no
│ 401 Unauth  │ ◀───────────────────────┘
└─────────────┘                         │
                                        ▼
                               ┌──────────────┐
                               │ Check Owner  │
                               └──────────────┘
                                    │
                              matches?
                                    │
                               yes  │  no
                                    ▼
                           ┌─────────────┐
                           │ 403 Forbid  │
                           └─────────────┘
                                    │
                                    │ yes
                                    ▼
                           ┌─────────────┐
                           │  Proceed    │
                           └─────────────┘
```

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| BETTER_AUTH_SECRET | Shared JWT signing secret | Yes |
| DATABASE_URL | Neon PostgreSQL connection string | Yes (for user storage) |

**Security Notes**:
- `BETTER_AUTH_SECRET` must be cryptographically random (min 256 bits)
- Same secret must be configured on both frontend and backend
- Never commit secrets to version control
