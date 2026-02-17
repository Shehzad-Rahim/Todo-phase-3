# Research: Authentication & Cross-Service Authorization

**Feature**: 001-cross-service-auth
**Date**: 2026-02-05
**Status**: Complete

## Research Questions

### 1. Better Auth JWT Configuration

**Decision**: Use Better Auth with JWT plugin, configure via `auth.ts` server-side configuration.

**Rationale**: Better Auth is the mandated auth provider per constitution. JWT plugin provides stateless token issuance required for cross-service auth.

**Key Findings**:
- Better Auth JWT plugin issues tokens with standard claims (`sub`, `exp`, `iat`)
- User ID is stored in `sub` claim by default
- Expiration is configurable via `expiresIn` option
- Tokens are accessible via `useSession()` hook on client

**Configuration Pattern**:
```typescript
// lib/auth.ts (server)
import { betterAuth } from "better-auth";
import { jwt } from "better-auth/plugins";

export const auth = betterAuth({
  plugins: [
    jwt({
      jwt: {
        expiresIn: "7d", // 7 days per spec
        // sub claim contains user.id by default
      }
    })
  ]
});
```

**Alternatives Considered**:
- NextAuth.js: More complex, heavier; Better Auth is simpler and constitution-mandated
- Custom JWT: Unnecessary; Better Auth handles issuance correctly

---

### 2. Frontend Token Storage & Propagation

**Decision**: Store token in memory/httpOnly cookie via Better Auth session; use fetch wrapper for automatic header attachment.

**Rationale**: Better Auth manages token storage securely. A centralized API client ensures all requests include the token without per-request handling.

**Key Findings**:
- Better Auth stores session token in httpOnly cookie for security
- JWT can be retrieved via `session.token` or dedicated endpoint
- Fetch wrapper pattern recommended for automatic header injection

**Implementation Pattern**:
```typescript
// lib/api-client.ts
import { authClient } from "./auth-client";

export async function apiClient<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const session = await authClient.getSession();
  const token = session?.token;

  const headers = new Headers(options.headers);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    throw new ApiError(response.status, await response.text());
  }

  return response.json();
}
```

**Alternatives Considered**:
- localStorage: Insecure, vulnerable to XSS
- Manual header attachment: Error-prone, violates FR-007

---

### 3. FastAPI JWT Verification

**Decision**: Use `PyJWT` library with `OAuth2PasswordBearer` for token extraction; create reusable dependency.

**Rationale**: PyJWT is lightweight, well-maintained, and recommended by FastAPI docs. OAuth2PasswordBearer automatically extracts bearer tokens from Authorization header.

**Key Findings**:
- `jwt.decode()` verifies signature AND expiration automatically
- `ExpiredSignatureError` raised for expired tokens
- `InvalidTokenError` raised for malformed/tampered tokens
- Leeway option handles clock skew (30 seconds default per spec)

**Implementation Pattern**:
```python
# auth/dependencies.py
import jwt
from jwt.exceptions import InvalidTokenError, ExpiredSignatureError
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

async def get_current_user_id(
    token: str = Depends(oauth2_scheme)
) -> str:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=["HS256"],
            leeway=30  # Clock skew tolerance
        )
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        return user_id
    except ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")
```

**Alternatives Considered**:
- python-jose: Heavier, less maintained than PyJWT
- fastapi-jwt-auth: Third-party wrapper; unnecessary abstraction

---

### 4. User Isolation Enforcement

**Decision**: Create `verify_user_ownership` dependency that compares path `user_id` with JWT `sub` claim.

**Rationale**: Dependency injection ensures consistent enforcement. Comparison happens after authentication, returning 403 on mismatch.

**Implementation Pattern**:
```python
async def verify_user_ownership(
    user_id: str,  # From path parameter
    current_user_id: str = Depends(get_current_user_id)
) -> str:
    if user_id != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this resource"
        )
    return current_user_id
```

**Alternatives Considered**:
- Middleware-based check: Less explicit, harder to test per-route
- Decorator pattern: Python decorators less composable than DI

---

### 5. Global Authentication Enforcement

**Decision**: Apply authentication dependency at router level for all `/users/{user_id}/*` routes.

**Rationale**: Router-level dependency ensures no endpoint can bypass auth. Individual routes still need `verify_user_ownership` for isolation.

**Implementation Pattern**:
```python
from fastapi import APIRouter, Depends

user_router = APIRouter(
    prefix="/users/{user_id}",
    dependencies=[Depends(get_current_user_id)]  # All routes require auth
)
```

---

## Technology Decisions Summary

| Component | Technology | Version |
|-----------|------------|---------|
| Frontend Framework | Next.js | 16+ |
| Frontend Language | TypeScript | 5.x |
| Frontend Auth | Better Auth | Latest |
| Backend Framework | FastAPI | 0.100+ |
| Backend Language | Python | 3.11+ |
| JWT Library (Backend) | PyJWT | 2.x |
| JWT Algorithm | HS256 | - |
| Token Expiration | 7 days | - |

## Open Items

None - all research questions resolved.
