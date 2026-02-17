# Frontend API Usage Contract

**Feature**: 003-frontend-todo
**Date**: 2026-02-06

## Overview

This document defines how the frontend consumes the Task API (Spec 2). The frontend does NOT define new endpoints—it consumes the existing contract.

## API Client Integration

### Base Configuration

The frontend uses a centralized API client (established in Spec 1) that automatically:
1. Attaches `Authorization: Bearer <jwt>` header to all requests
2. Handles 401 responses by redirecting to login
3. Sets `Content-Type: application/json`

**Existing Client** (`lib/api-client.ts`):
```typescript
export const api = {
  get: <T>(endpoint: string) => apiClient<T>(endpoint, { method: "GET" }),
  post: <T>(endpoint: string, data: unknown) => apiClient<T>(...),
  put: <T>(endpoint: string, data: unknown) => apiClient<T>(...),
  delete: <T>(endpoint: string) => apiClient<T>(endpoint, { method: "DELETE" }),
  // PATCH to be added for toggle endpoint
  patch: <T>(endpoint: string) => apiClient<T>(endpoint, { method: "PATCH" }),
};
```

---

## Task API Methods

### Implementation: `lib/tasks.ts`

```typescript
import { api } from './api-client';
import type { Task, TaskCreate, TaskUpdate, TaskListResponse } from '@/types/task';

const TASKS_BASE = '/api/v1/users';

export const tasksApi = {
  /**
   * List all tasks for a user
   * GET /api/v1/users/{user_id}/tasks
   */
  list: (userId: string): Promise<TaskListResponse> =>
    api.get<TaskListResponse>(`${TASKS_BASE}/${userId}/tasks`),

  /**
   * Create a new task
   * POST /api/v1/users/{user_id}/tasks
   */
  create: (userId: string, data: TaskCreate): Promise<Task> =>
    api.post<Task>(`${TASKS_BASE}/${userId}/tasks`, data),

  /**
   * Update a task (partial update)
   * PUT /api/v1/users/{user_id}/tasks/{task_id}
   */
  update: (userId: string, taskId: string, data: TaskUpdate): Promise<Task> =>
    api.put<Task>(`${TASKS_BASE}/${userId}/tasks/${taskId}`, data),

  /**
   * Delete a task
   * DELETE /api/v1/users/{user_id}/tasks/{task_id}
   */
  delete: (userId: string, taskId: string): Promise<void> =>
    api.delete<void>(`${TASKS_BASE}/${userId}/tasks/${taskId}`),

  /**
   * Toggle task completion status
   * PATCH /api/v1/users/{user_id}/tasks/{task_id}/complete
   */
  toggleComplete: (userId: string, taskId: string): Promise<Task> =>
    api.patch<Task>(`${TASKS_BASE}/${userId}/tasks/${taskId}/complete`),
};
```

---

## Endpoint Usage Matrix

| Operation | Method | Endpoint | Request Body | Response |
|-----------|--------|----------|--------------|----------|
| List tasks | GET | `/users/{user_id}/tasks` | - | `{ tasks: Task[] }` |
| Create task | POST | `/users/{user_id}/tasks` | `{ title: string }` | `Task` |
| Update task | PUT | `/users/{user_id}/tasks/{task_id}` | `{ title?: string }` | `Task` |
| Delete task | DELETE | `/users/{user_id}/tasks/{task_id}` | - | `204 No Content` |
| Toggle complete | PATCH | `/users/{user_id}/tasks/{task_id}/complete` | - | `Task` |

---

## Error Handling

The frontend handles API errors according to this mapping:

| HTTP Status | Error Type | Frontend Action |
|-------------|------------|-----------------|
| 200-299 | Success | Process response |
| 400 | Validation Error | Display field errors |
| 401 | Unauthorized | Clear session, redirect to `/login` |
| 403 | Forbidden | Display "permission denied" message |
| 404 | Not Found | Remove item from UI, display message |
| 500+ | Server Error | Display "try again" message |
| Network Error | Connection Failed | Display "check connection" message |

### Error Response Structures

**Standard Error** (401, 403, 404, 500):
```json
{
  "detail": "Human-readable error message"
}
```

**Validation Error** (400):
```json
{
  "detail": [
    {
      "loc": ["body", "title"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

---

## User ID Resolution

The `user_id` parameter for all endpoints is obtained from the Better Auth session:

```typescript
import { authClient } from '@/lib/auth-client';

async function getUserId(): Promise<string | null> {
  const session = await authClient.getSession();
  return session?.data?.user?.id ?? null;
}
```

**Important**: The `user_id` in the URL path MUST match the `sub` claim in the JWT. The backend enforces this—any mismatch returns 403 Forbidden.

---

## Request/Response Examples

### List Tasks

**Request**:
```http
GET /api/v1/users/user_abc123/tasks HTTP/1.1
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
```

**Response** (200 OK):
```json
{
  "tasks": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "user_id": "user_abc123",
      "title": "Buy groceries",
      "is_completed": false,
      "created_at": "2026-02-06T10:30:00Z",
      "updated_at": "2026-02-06T10:30:00Z"
    }
  ]
}
```

### Create Task

**Request**:
```http
POST /api/v1/users/user_abc123/tasks HTTP/1.1
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
Content-Type: application/json

{
  "title": "Buy groceries"
}
```

**Response** (201 Created):
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "user_abc123",
  "title": "Buy groceries",
  "is_completed": false,
  "created_at": "2026-02-06T10:30:00Z",
  "updated_at": "2026-02-06T10:30:00Z"
}
```

### Update Task

**Request**:
```http
PUT /api/v1/users/user_abc123/tasks/550e8400-e29b-41d4-a716-446655440000 HTTP/1.1
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
Content-Type: application/json

{
  "title": "Buy groceries and milk"
}
```

**Response** (200 OK):
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "user_abc123",
  "title": "Buy groceries and milk",
  "is_completed": false,
  "created_at": "2026-02-06T10:30:00Z",
  "updated_at": "2026-02-06T10:35:00Z"
}
```

### Toggle Completion

**Request**:
```http
PATCH /api/v1/users/user_abc123/tasks/550e8400-e29b-41d4-a716-446655440000/complete HTTP/1.1
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
```

**Response** (200 OK):
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "user_abc123",
  "title": "Buy groceries and milk",
  "is_completed": true,
  "created_at": "2026-02-06T10:30:00Z",
  "updated_at": "2026-02-06T10:40:00Z"
}
```

### Delete Task

**Request**:
```http
DELETE /api/v1/users/user_abc123/tasks/550e8400-e29b-41d4-a716-446655440000 HTTP/1.1
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
```

**Response** (204 No Content):
```
(empty body)
```

---

## Pessimistic Update Pattern

The frontend uses pessimistic updates (wait for API confirmation before updating UI):

```typescript
// Example: Create task
async function handleCreateTask(title: string) {
  setIsSubmitting(true);
  try {
    const newTask = await tasksApi.create(userId, { title });
    // Only update UI after API success
    await refetchTasks();
    setTitle(''); // Clear form
  } catch (error) {
    // Show error, preserve form state
    setError(getErrorMessage(error));
  } finally {
    setIsSubmitting(false);
  }
}
```

This ensures the UI always reflects the actual backend state.
