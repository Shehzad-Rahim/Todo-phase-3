# Quickstart: Frontend Todo Application

**Feature**: 003-frontend-todo
**Date**: 2026-02-06

## Prerequisites

Before implementing this feature, ensure:

1. **Spec 1 (Auth) is complete**: Frontend auth (Better Auth) must be working
2. **Spec 2 (Backend API) is running**: Task API endpoints must be available
3. **Environment configured**: Both frontend and backend `.env` files set up

## Environment Setup

### Frontend Environment Variables

Ensure these are set in `frontend/.env.local`:

```bash
# Better Auth URL (for authentication)
NEXT_PUBLIC_BETTER_AUTH_URL=http://localhost:3000

# Backend API URL (for task operations)
NEXT_PUBLIC_API_URL=http://localhost:8000

# Better Auth secret (server-side only)
BETTER_AUTH_SECRET=your-shared-secret-here
```

### Backend Environment Variables

Ensure these are set in `backend/.env`:

```bash
# Better Auth secret (must match frontend)
BETTER_AUTH_SECRET=your-shared-secret-here

# Database connection
DATABASE_URL=postgresql://...
```

## Verification Steps

### Step 1: Verify Auth System

```bash
# Start frontend
cd frontend && npm run dev

# Navigate to http://localhost:3000/signup
# Create a test account
# Verify you can sign in and sign out
```

### Step 2: Verify Backend API

```bash
# Start backend
cd backend && uvicorn app.main:app --reload

# Test API is running
curl http://localhost:8000/health

# Should return: {"status": "healthy"}
```

### Step 3: Verify JWT Flow

After signing in, open browser dev tools:
1. Go to Application > Cookies
2. Find `better-auth.session_token`
3. Copy the token

Test API with token:
```bash
# Replace {token} and {user_id} with actual values
curl -H "Authorization: Bearer {token}" \
  http://localhost:8000/api/v1/users/{user_id}/tasks

# Should return: {"tasks": []}
```

## Implementation Order

Follow this order for smooth development:

### Phase 1: Route Protection
1. Create `frontend/middleware.ts`
2. Configure protected routes (`/tasks`)
3. Configure auth routes (`/login`, `/signup`)
4. Test redirect behavior

### Phase 2: Task API Layer
1. Create `frontend/types/task.ts`
2. Add `patch` method to `frontend/lib/api-client.ts`
3. Create `frontend/lib/tasks.ts`
4. Test API methods in browser console

### Phase 3: Task List UI
1. Create `frontend/app/tasks/page.tsx`
2. Create `frontend/components/tasks/task-list.tsx`
3. Create `frontend/components/tasks/task-item.tsx`
4. Create `frontend/components/tasks/empty-state.tsx`
5. Test task list rendering

### Phase 4: Task Operations
1. Create `frontend/components/tasks/task-form.tsx` (create)
2. Add toggle completion to `task-item.tsx`
3. Add inline editing to `task-item.tsx`
4. Create `frontend/components/tasks/delete-confirmation.tsx`
5. Test all CRUD operations

### Phase 5: Polish
1. Create `frontend/components/ui/loading-spinner.tsx`
2. Create `frontend/components/ui/error-message.tsx`
3. Add responsive styles
4. Test on mobile viewport

## Key Files to Create

```
frontend/
├── middleware.ts                      # Route protection
├── app/tasks/
│   ├── page.tsx                       # Task list page
│   └── loading.tsx                    # Loading state
├── components/
│   ├── tasks/
│   │   ├── task-list.tsx
│   │   ├── task-item.tsx
│   │   ├── task-form.tsx
│   │   ├── delete-confirmation.tsx
│   │   └── empty-state.tsx
│   └── ui/
│       ├── loading-spinner.tsx
│       ├── error-message.tsx
│       └── button.tsx
├── lib/
│   └── tasks.ts                       # Task API methods
├── hooks/
│   ├── use-tasks.ts
│   └── use-auth-guard.ts
└── types/
    └── task.ts
```

## Testing Checklist

After implementation, verify:

### Authentication Flow
- [ ] Unauthenticated user visiting `/tasks` → redirected to `/login`
- [ ] Authenticated user visiting `/login` → redirected to `/tasks`
- [ ] Sign out clears session and redirects to `/login`
- [ ] Session persists across page refresh

### Task CRUD
- [ ] Empty state shown when no tasks
- [ ] Can create a task with title
- [ ] Empty title validation prevents submission
- [ ] Task appears in list after creation
- [ ] Can toggle task completion
- [ ] Completed tasks visually distinguished
- [ ] Can edit task title inline
- [ ] Can cancel edit without saving
- [ ] Delete shows confirmation
- [ ] Confirmed delete removes task
- [ ] Canceled delete preserves task

### Error Handling
- [ ] Loading spinner shown during fetch
- [ ] Error message shown on API failure
- [ ] Retry option works
- [ ] 401 error redirects to login
- [ ] Network error shows friendly message

### Responsive Design
- [ ] UI works at 320px width
- [ ] UI works at 768px width
- [ ] UI works at 1024px+ width
- [ ] Touch targets are at least 44x44px

## Common Issues

### Issue: 401 Unauthorized on API calls

**Cause**: JWT not being attached to requests

**Fix**: Check `api-client.ts` is correctly getting session token:
```typescript
const session = await authClient.getSession();
if (session?.data?.session?.token) {
  headers.set("Authorization", `Bearer ${session.data.session.token}`);
}
```

### Issue: Infinite redirect loop

**Cause**: Middleware redirect logic issue

**Fix**: Check middleware is correctly detecting auth state:
```typescript
const token = request.cookies.get('better-auth.session_token');
// Use optional chaining - token might be undefined
```

### Issue: Tasks not refreshing after mutation

**Cause**: Missing refetch after API call

**Fix**: Call refetch after successful mutations:
```typescript
await tasksApi.create(userId, { title });
await refetch(); // Refresh the list
```

### Issue: CORS errors

**Cause**: Backend not allowing frontend origin

**Fix**: Ensure backend CORS middleware allows `http://localhost:3000`:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    ...
)
```

## API Endpoints Reference

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/api/v1/users/{user_id}/tasks` | List all tasks |
| POST | `/api/v1/users/{user_id}/tasks` | Create task |
| GET | `/api/v1/users/{user_id}/tasks/{task_id}` | Get single task |
| PUT | `/api/v1/users/{user_id}/tasks/{task_id}` | Update task |
| DELETE | `/api/v1/users/{user_id}/tasks/{task_id}` | Delete task |
| PATCH | `/api/v1/users/{user_id}/tasks/{task_id}/complete` | Toggle completion |

All endpoints require `Authorization: Bearer <jwt>` header.
