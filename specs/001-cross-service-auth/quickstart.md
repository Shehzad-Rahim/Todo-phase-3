# Quickstart: Authentication & Cross-Service Authorization

**Feature**: 001-cross-service-auth
**Date**: 2026-02-05

## Prerequisites

- Node.js 20+
- Python 3.11+
- PostgreSQL (Neon Serverless recommended)
- Environment variables configured

## Environment Setup

Create `.env` files in both frontend and backend directories:

### Frontend (`frontend/.env.local`)
```bash
# Better Auth Configuration
BETTER_AUTH_SECRET=your-256-bit-secret-here  # Generate: openssl rand -hex 32
BETTER_AUTH_URL=http://localhost:3000

# Backend API
NEXT_PUBLIC_API_URL=http://localhost:8000

# Database (for Better Auth user storage)
DATABASE_URL=postgresql://user:pass@host/db
```

### Backend (`backend/.env`)
```bash
# JWT Configuration (must match frontend BETTER_AUTH_SECRET)
BETTER_AUTH_SECRET=your-256-bit-secret-here

# Database
DATABASE_URL=postgresql://user:pass@host/db
```

## Frontend Setup

### 1. Install Dependencies
```bash
cd frontend
npm install better-auth
```

### 2. Configure Better Auth Server
```typescript
// frontend/lib/auth.ts
import { betterAuth } from "better-auth";
import { jwt } from "better-auth/plugins";
import { Pool } from "pg";

export const auth = betterAuth({
  database: new Pool({
    connectionString: process.env.DATABASE_URL,
  }),
  plugins: [
    jwt({
      jwt: {
        expiresIn: "7d",
      },
    }),
  ],
});
```

### 3. Configure Better Auth Client
```typescript
// frontend/lib/auth-client.ts
import { createAuthClient } from "better-auth/client";

export const authClient = createAuthClient({
  baseURL: process.env.BETTER_AUTH_URL,
});
```

### 4. Create API Client with Auto Token Attachment
```typescript
// frontend/lib/api-client.ts
import { authClient } from "./auth-client";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL;

export async function apiClient<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const session = await authClient.getSession();

  const headers = new Headers(options.headers);
  headers.set("Content-Type", "application/json");

  if (session?.token) {
    headers.set("Authorization", `Bearer ${session.token}`);
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    if (response.status === 401) {
      // Redirect to login
      window.location.href = "/login";
      throw new Error("Unauthorized");
    }
    throw new Error(`API Error: ${response.status}`);
  }

  return response.json();
}
```

### 5. Create Auth API Routes
```typescript
// frontend/app/api/auth/[...all]/route.ts
import { auth } from "@/lib/auth";
import { toNextJsHandler } from "better-auth/next-js";

export const { GET, POST } = toNextJsHandler(auth);
```

## Backend Setup

### 1. Install Dependencies
```bash
cd backend
pip install fastapi uvicorn pyjwt[crypto] python-dotenv pydantic-settings
```

### 2. Create Auth Configuration
```python
# backend/app/core/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    better_auth_secret: str
    database_url: str

    class Config:
        env_file = ".env"

settings = Settings()
```

### 3. Create JWT Dependencies
```python
# backend/app/auth/dependencies.py
from typing import Annotated
import jwt
from jwt.exceptions import InvalidTokenError, ExpiredSignatureError
from fastapi import Depends, HTTPException, status, Path
from fastapi.security import OAuth2PasswordBearer

from app.core.config import settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

async def get_current_user_id(
    token: Annotated[str, Depends(oauth2_scheme)]
) -> str:
    """Extract and verify user ID from JWT."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token,
            settings.better_auth_secret,
            algorithms=["HS256"],
            leeway=30,  # Clock skew tolerance
        )
        user_id: str | None = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        return user_id
    except ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except InvalidTokenError:
        raise credentials_exception


async def verify_user_ownership(
    user_id: Annotated[str, Path()],
    current_user_id: Annotated[str, Depends(get_current_user_id)]
) -> str:
    """Verify path user_id matches JWT sub claim."""
    if user_id != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this resource"
        )
    return current_user_id


# Type aliases for route signatures
CurrentUserId = Annotated[str, Depends(get_current_user_id)]
VerifiedUserId = Annotated[str, Depends(verify_user_ownership)]
```

### 4. Create Protected Router
```python
# backend/app/api/v1/users.py
from fastapi import APIRouter, Depends

from app.auth.dependencies import get_current_user_id, VerifiedUserId

router = APIRouter(
    prefix="/users/{user_id}",
    dependencies=[Depends(get_current_user_id)],  # All routes require auth
)

@router.get("/tasks")
async def list_tasks(verified_user: VerifiedUserId):
    """List tasks for the authenticated user."""
    # Task CRUD logic will be added in separate spec
    return {"user_id": verified_user, "tasks": []}
```

### 5. Create Main App
```python
# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import users

app = FastAPI(title="Todo API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router, prefix="/api/v1")
```

## Verification Steps

### 1. Start Services
```bash
# Terminal 1: Frontend
cd frontend && npm run dev

# Terminal 2: Backend
cd backend && uvicorn app.main:app --reload
```

### 2. Test Authentication Flow
1. Open http://localhost:3000
2. Register a new account
3. Sign in with credentials
4. Verify JWT is stored (check browser dev tools)

### 3. Test Backend Authorization
```bash
# Without token - should return 401
curl http://localhost:8000/api/v1/users/123/tasks

# With valid token, matching user - should return 200
curl -H "Authorization: Bearer <your-jwt>" \
  http://localhost:8000/api/v1/users/<your-user-id>/tasks

# With valid token, different user - should return 403
curl -H "Authorization: Bearer <your-jwt>" \
  http://localhost:8000/api/v1/users/different-user-id/tasks
```

## Troubleshooting

| Issue | Cause | Solution |
|-------|-------|----------|
| 401 on all requests | Secret mismatch | Ensure `BETTER_AUTH_SECRET` is identical in frontend and backend |
| Token not attached | Session not loaded | Ensure `authClient.getSession()` is called before API requests |
| CORS errors | Origin not allowed | Add frontend URL to `allow_origins` in CORS middleware |
| Clock skew errors | Server time drift | Increase `leeway` parameter in `jwt.decode()` |
