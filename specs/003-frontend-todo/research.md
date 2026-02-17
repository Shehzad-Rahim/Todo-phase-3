# Research: Frontend Todo Application

**Feature**: 003-frontend-todo
**Date**: 2026-02-06
**Status**: Complete

## Overview

Research findings for implementing the frontend todo application. This feature extends the existing Next.js frontend (from Spec 1) to add task management UI.

---

## 1. Next.js App Router Route Protection

**Question**: How to protect routes in Next.js 16+ App Router?

**Decision**: Use Next.js middleware for route protection

**Rationale**:
- Middleware runs before page rendering, preventing flash of protected content
- Centralized protection logic instead of per-page guards
- Can check session cookie/token before route access
- Works with both server and client components

**Implementation Pattern**:
```typescript
// middleware.ts
import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

const protectedRoutes = ['/tasks'];
const authRoutes = ['/login', '/signup'];

export function middleware(request: NextRequest) {
  const token = request.cookies.get('better-auth.session_token');
  const { pathname } = request.nextUrl;

  // Redirect unauthenticated users from protected routes
  if (protectedRoutes.some(route => pathname.startsWith(route))) {
    if (!token) {
      return NextResponse.redirect(new URL('/login', request.url));
    }
  }

  // Redirect authenticated users from auth routes
  if (authRoutes.includes(pathname)) {
    if (token) {
      return NextResponse.redirect(new URL('/tasks', request.url));
    }
  }

  return NextResponse.next();
}

export const config = {
  matcher: ['/tasks/:path*', '/login', '/signup']
};
```

**Alternatives Considered**:
| Alternative | Rejected Because |
|-------------|------------------|
| Per-page useEffect guards | Flash of content before redirect; duplicated logic |
| Server component session check | Works but middleware is cleaner for redirects |
| Higher-order component wrapper | Not compatible with App Router patterns |

---

## 2. Better Auth Session Access in Client Components

**Question**: How to access user session/JWT in client components for API calls?

**Decision**: Use Better Auth's `useSession` hook and `getSession` method

**Rationale**:
- `useSession()` hook provides reactive session state for UI
- `getSession()` async method for imperative access (API calls)
- Already implemented in Spec 1's auth-client.ts
- Handles token refresh automatically

**Existing Implementation** (from Spec 1):
```typescript
// lib/auth-client.ts
import { createAuthClient } from "better-auth/react";

export const authClient = createAuthClient({
  baseURL: process.env.NEXT_PUBLIC_BETTER_AUTH_URL || "http://localhost:3000",
});

export const { signIn, signUp, signOut, useSession } = authClient;
```

**Usage Pattern**:
```typescript
// In components
const { data: session, isPending } = useSession();
const userId = session?.user?.id;

// In API client (existing)
const session = await authClient.getSession();
const token = session?.data?.session?.token;
```

**Alternatives Considered**:
| Alternative | Rejected Because |
|-------------|------------------|
| Manual token storage in localStorage | Less secure; Better Auth handles it |
| React Context for session | Duplicates Better Auth functionality |

---

## 3. Task API Integration Pattern

**Question**: How to structure task API calls using existing api-client?

**Decision**: Create dedicated task API module with typed methods

**Rationale**:
- Centralizes all task-related API logic
- Provides TypeScript type safety
- Leverages existing api-client for JWT attachment
- Clear separation between API layer and UI components

**Implementation Pattern**:
```typescript
// lib/tasks.ts
import { api } from './api-client';
import type { Task, TaskCreate, TaskUpdate } from '@/types/task';

export const tasksApi = {
  list: (userId: string) =>
    api.get<{ tasks: Task[] }>(`/api/v1/users/${userId}/tasks`),

  create: (userId: string, data: TaskCreate) =>
    api.post<Task>(`/api/v1/users/${userId}/tasks`, data),

  update: (userId: string, taskId: string, data: TaskUpdate) =>
    api.put<Task>(`/api/v1/users/${userId}/tasks/${taskId}`, data),

  delete: (userId: string, taskId: string) =>
    api.delete<void>(`/api/v1/users/${userId}/tasks/${taskId}`),

  toggleComplete: (userId: string, taskId: string) =>
    api.patch<Task>(`/api/v1/users/${userId}/tasks/${taskId}/complete`),
};
```

**Note**: Need to add `patch` method to existing api-client.

---

## 4. State Management Approach

**Question**: What state management solution for task list?

**Decision**: React useState + useEffect with custom hook

**Rationale**:
- Task list is single-page, localized state
- No cross-page state sharing needed
- React built-ins sufficient; no external library overhead
- Pessimistic updates mean state syncs with server on each operation
- Custom hook encapsulates fetch logic cleanly

**Implementation Pattern**:
```typescript
// hooks/use-tasks.ts
export function useTasks(userId: string | undefined) {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchTasks = useCallback(async () => {
    if (!userId) return;
    setIsLoading(true);
    setError(null);
    try {
      const data = await tasksApi.list(userId);
      setTasks(data.tasks);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setIsLoading(false);
    }
  }, [userId]);

  useEffect(() => {
    fetchTasks();
  }, [fetchTasks]);

  return { tasks, isLoading, error, refetch: fetchTasks };
}
```

**Alternatives Considered**:
| Alternative | Rejected Because |
|-------------|------------------|
| Redux/Zustand | Overkill for single-page state |
| React Query/SWR | Good but adds dependency; simple fetch sufficient |
| Server components with streaming | Complex for interactive CRUD operations |

---

## 5. Inline Editing vs Modal Editing

**Question**: Should task editing use inline editing or a modal?

**Decision**: Inline editing

**Rationale**:
- Faster interaction (no modal open/close)
- More intuitive for quick title changes
- Less visual disruption
- Common pattern in todo applications (Todoist, Things, etc.)
- Simpler implementation

**Implementation Pattern**:
```typescript
// components/tasks/task-item.tsx
const [isEditing, setIsEditing] = useState(false);
const [editValue, setEditValue] = useState(task.title);

if (isEditing) {
  return (
    <input
      value={editValue}
      onChange={(e) => setEditValue(e.target.value)}
      onBlur={() => handleSave()}
      onKeyDown={(e) => {
        if (e.key === 'Enter') handleSave();
        if (e.key === 'Escape') handleCancel();
      }}
      autoFocus
    />
  );
}
```

**Alternatives Considered**:
| Alternative | Rejected Because |
|-------------|------------------|
| Modal dialog | Slower UX for simple title edit |
| Separate edit page | Over-engineered for single field |
| Contenteditable | Poor accessibility; inconsistent behavior |

---

## 6. Delete Confirmation UX

**Question**: How to implement delete confirmation?

**Decision**: Inline confirmation dialog (not browser confirm())

**Rationale**:
- Better UX than native `confirm()` dialog
- Consistent styling with application
- Can be positioned near delete button
- More accessible with proper focus management

**Implementation Pattern**:
```typescript
// Simple inline confirmation
const [confirmingDelete, setConfirmingDelete] = useState(false);

{confirmingDelete ? (
  <div className="confirm-delete">
    <span>Delete this task?</span>
    <button onClick={handleDelete}>Yes</button>
    <button onClick={() => setConfirmingDelete(false)}>No</button>
  </div>
) : (
  <button onClick={() => setConfirmingDelete(true)}>Delete</button>
)}
```

**Alternatives Considered**:
| Alternative | Rejected Because |
|-------------|------------------|
| `window.confirm()` | Poor UX; inconsistent styling |
| Full modal dialog | Heavy for simple confirmation |
| Swipe-to-delete | Mobile-only; not suitable for desktop |

---

## 7. Responsive Design Approach

**Question**: How to implement responsive layout for 320px-1024px+ range?

**Decision**: CSS Flexbox/Grid with mobile-first breakpoints

**Rationale**:
- Flexbox handles task list layout naturally
- Mobile-first ensures base styles work on smallest screens
- Tailwind (if used) or CSS custom properties for breakpoints
- Touch targets via padding/min-height

**Breakpoints**:
| Viewport | Width | Layout |
|----------|-------|--------|
| Mobile | 320px - 767px | Single column, stacked actions |
| Tablet | 768px - 1023px | Single column, inline actions |
| Desktop | 1024px+ | Centered container, inline actions |

**Touch Target Pattern**:
```css
.task-action-button {
  min-width: 44px;
  min-height: 44px;
  padding: 12px;
}
```

---

## 8. Error Message Strategy

**Question**: How to transform API errors to user-friendly messages?

**Decision**: Error code mapping with fallback

**Rationale**:
- Users don't need to see technical details
- Consistent messaging across the app
- Actionable guidance where possible

**Error Mapping**:
| HTTP Status | User Message |
|-------------|--------------|
| 401 | "Please sign in to continue" (then redirect) |
| 403 | "You don't have permission to access this task" |
| 404 | "This task no longer exists" |
| 400 | "Please check your input and try again" |
| 500+ | "Something went wrong. Please try again." |
| Network | "Unable to connect. Check your internet connection." |

**Implementation Pattern**:
```typescript
export function getErrorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    switch (error.status) {
      case 403: return "You don't have permission to access this task";
      case 404: return "This task no longer exists";
      case 400: return "Please check your input and try again";
      default: return "Something went wrong. Please try again.";
    }
  }
  if (error instanceof TypeError && error.message.includes('fetch')) {
    return "Unable to connect. Check your internet connection.";
  }
  return "An unexpected error occurred";
}
```

---

## Summary of Decisions

| Topic | Decision |
|-------|----------|
| Route Protection | Next.js middleware |
| Session Access | Better Auth useSession/getSession |
| API Structure | Typed task API module |
| State Management | React useState + custom hook |
| Task Editing | Inline editing |
| Delete Confirmation | Inline dialog |
| Responsive Design | Mobile-first flexbox |
| Error Messages | Status code mapping |

All decisions align with constitution principles and leverage existing infrastructure from Spec 1.
