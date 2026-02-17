# Implementation Plan: Frontend Todo Application

**Branch**: `003-frontend-todo` | **Date**: 2026-02-06 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/003-frontend-todo/spec.md`

## Summary

Implement a responsive Next.js frontend application that enables authenticated users to manage todo tasks through a complete CRUD interface. The application integrates with the existing Better Auth system (Spec 1) for authentication and consumes the Task API (Spec 2) for all data operations. Key focus areas include protected routing, automatic JWT propagation, responsive UI, and comprehensive error handling.

**Key Decisions**:
- Leverage existing auth infrastructure from Spec 1 (Better Auth + API client)
- Pessimistic updates (wait for API confirmation before UI update)
- Automatic task list refresh after mutations
- Inline editing for tasks (no modal)
- Confirmation dialog for delete operations
- React state management (no external state library needed)

## Technical Context

**Language/Version**: TypeScript 5.x (strict mode)
**Primary Dependencies**: Next.js 16+ (App Router), Better Auth, React 18+
**Storage**: N/A (frontend only - all data via API)
**Testing**: Jest + React Testing Library
**Target Platform**: Web browsers (Chrome, Firefox, Safari, Edge)
**Project Type**: Web application (frontend only - extends existing project)
**Performance Goals**: Task list renders < 500ms, UI interactions < 100ms perceived latency
**Constraints**: No direct database access, no business logic, must use existing auth system
**Scale/Scope**: Single user session, unlimited tasks per user

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Verification |
|-----------|--------|--------------|
| I. User Isolation | ✅ PASS | API client includes user_id from JWT in all task endpoints; backend enforces ownership |
| II. Stateless Authentication | ✅ PASS | Using existing Better Auth JWT system; no session storage on frontend |
| III. Single Source of Truth for Identity | ✅ PASS | User ID derived from JWT `sub` claim via authClient; passed to API endpoints |
| IV. API Contract Stability | ✅ PASS | Consuming existing Task API contract (Spec 2); no endpoint changes |
| V. Spec-First Development | ✅ PASS | Implementation follows approved spec.md |

**Technology Compliance**:
| Constraint | Constitution | Plan | Status |
|------------|--------------|------|--------|
| Frontend Framework | Next.js 16+ | Next.js 16+ (App Router) | ✅ |
| Frontend Language | TypeScript (strict) | TypeScript 5.x (strict) | ✅ |
| Frontend Auth | Better Auth | Better Auth (existing) | ✅ |
| Database Access | PROHIBITED | N/A (API only) | ✅ |
| Backend Logic | PROHIBITED | N/A (UI only) | ✅ |

**Architecture Compliance**:
| Constraint | Constitution | Plan | Status |
|------------|--------------|------|--------|
| Service Separation | Frontend/Backend separate | Frontend only, consumes API | ✅ |
| Communication Protocol | HTTP REST | Fetch via existing api-client | ✅ |
| Unidirectional Calls | Backend MUST NOT call frontend | N/A (frontend only) | ✅ |
| Secret Management | Environment variables only | NEXT_PUBLIC_API_URL env var | ✅ |

## Project Structure

### Documentation (this feature)

```text
specs/003-frontend-todo/
├── spec.md              # Feature specification
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   └── frontend-api-usage.md  # API consumption patterns
├── checklists/
│   └── requirements.md  # Spec quality checklist
└── tasks.md             # Phase 2 output (/sp.tasks command)
```

### Source Code (repository root)

```text
frontend/
├── app/
│   ├── layout.tsx                    # Root layout (existing)
│   ├── page.tsx                      # Home/redirect (existing)
│   ├── login/
│   │   └── page.tsx                  # Login page (existing from Spec 1)
│   ├── signup/
│   │   └── page.tsx                  # Signup page (existing from Spec 1)
│   └── tasks/
│       ├── page.tsx                  # Task list page (NEW)
│       └── loading.tsx               # Loading state (NEW)
├── components/
│   ├── auth/
│   │   ├── login-form.tsx            # (existing from Spec 1)
│   │   └── signup-form.tsx           # (existing from Spec 1)
│   ├── tasks/
│   │   ├── task-list.tsx             # Task list container (NEW)
│   │   ├── task-item.tsx             # Individual task row (NEW)
│   │   ├── task-form.tsx             # Create task form (NEW)
│   │   ├── delete-confirmation.tsx   # Delete dialog (NEW)
│   │   └── empty-state.tsx           # No tasks message (NEW)
│   └── ui/
│       ├── loading-spinner.tsx       # Loading indicator (NEW)
│       ├── error-message.tsx         # Error display (NEW)
│       └── button.tsx                # Reusable button (NEW)
├── lib/
│   ├── auth.ts                       # Better Auth server config (existing)
│   ├── auth-client.ts                # Better Auth client (existing)
│   ├── api-client.ts                 # API client with JWT (existing)
│   └── tasks.ts                      # Task API methods (NEW)
├── hooks/
│   ├── use-tasks.ts                  # Task data fetching hook (NEW)
│   └── use-auth-guard.ts             # Protected route hook (NEW)
├── types/
│   └── task.ts                       # Task TypeScript types (NEW)
└── middleware.ts                     # Route protection middleware (NEW)
```

**Structure Decision**: Extends existing web application structure from Spec 1. All new task-related code organized under `/tasks/` route and `/components/tasks/` directory. Shared UI components in `/components/ui/`. Hooks pattern for data fetching and auth protection.

## Complexity Tracking

> No violations requiring justification. Design adheres to constitution constraints.

| Aspect | Complexity Level | Justification |
|--------|------------------|---------------|
| State Management | Low | React useState/useEffect sufficient for single-page task list |
| UI Framework | Low | Native CSS/Tailwind; no complex UI library needed |
| Data Fetching | Low | Simple fetch with existing api-client; no caching layer |
| Form Handling | Low | Controlled components with inline validation |

## Implementation Phases

### Phase 1: Route Protection & Navigation

**Objective**: Establish protected routes and navigation structure.

**Tasks**:
1. Create Next.js middleware for route protection
2. Configure redirect logic (unauth → login, auth → tasks)
3. Update home page to redirect appropriately
4. Add sign-out functionality with navigation

**Done when**:
- Unauthenticated users redirected to /login from /tasks
- Authenticated users redirected to /tasks from /login and /signup
- Sign-out clears session and redirects to /login

**Dependencies**: Spec 1 auth implementation (complete)

---

### Phase 2: Task API Integration Layer

**Objective**: Create typed task API methods using existing api-client.

**Tasks**:
1. Define Task TypeScript types matching API contract
2. Create task API methods (list, create, update, delete, toggle)
3. Add PATCH method to api-client for toggle endpoint
4. Implement error handling for 401/403/404 responses

**Done when**:
- All task endpoints callable via typed methods
- API errors transformed to user-friendly messages
- JWT automatically attached to all requests

**Dependencies**: Phase 1, Spec 2 API contract

---

### Phase 3: Task List View

**Objective**: Implement core task list display with loading/error states.

**Tasks**:
1. Create tasks page with data fetching
2. Implement task list component with task items
3. Add loading state during fetch
4. Add error state with retry option
5. Add empty state for no tasks

**Done when**:
- Task list displays all user tasks
- Loading spinner shows during fetch
- Error message displays on failure with retry
- Empty state guides user to create first task

**Dependencies**: Phase 2

---

### Phase 4: Task Creation

**Objective**: Implement task creation with validation.

**Tasks**:
1. Create task input form component
2. Implement client-side validation (non-empty, max 255 chars)
3. Add loading state during submission
4. Clear form and refresh list on success
5. Preserve form data and show error on failure

**Done when**:
- Users can create tasks with title input
- Empty submissions prevented with validation
- Duplicate submissions prevented during API call
- Task list refreshes after successful creation

**Dependencies**: Phase 3

---

### Phase 5: Task Completion Toggle

**Objective**: Implement completion status toggle with visual feedback.

**Tasks**:
1. Add checkbox/toggle to task item
2. Implement toggle API call on click
3. Add per-item loading state
4. Visual distinction for completed tasks (strikethrough/dimmed)
5. Revert on failure with error message

**Done when**:
- Users can toggle completion with one click
- Completed tasks visually distinguished
- Loading indicator shows during toggle
- Failed toggles revert with error

**Dependencies**: Phase 3

---

### Phase 6: Task Editing

**Objective**: Implement inline task title editing.

**Tasks**:
1. Add edit mode activation (click/button)
2. Implement inline input with current title
3. Add save and cancel actions
4. Validate non-empty title
5. Refresh list after successful update

**Done when**:
- Users can edit task titles inline
- Cancel restores original title
- Empty title prevented
- List reflects changes after save

**Dependencies**: Phase 5

---

### Phase 7: Task Deletion

**Objective**: Implement task deletion with confirmation.

**Tasks**:
1. Add delete button to task item
2. Create confirmation dialog component
3. Implement delete API call on confirm
4. Remove task from list on success
5. Show error message on failure

**Done when**:
- Delete requires confirmation
- Confirmed delete removes task
- Canceled delete preserves task
- Failed delete shows error

**Dependencies**: Phase 5

---

### Phase 8: Responsive Layout & Polish

**Objective**: Ensure UI works across all viewport sizes.

**Tasks**:
1. Implement responsive task list layout
2. Ensure touch targets ≥ 44x44px on mobile
3. Test and fix mobile (320px), tablet (768px), desktop (1024px+)
4. Add focus states for accessibility
5. Final error message polish

**Done when**:
- UI functions on all target viewports
- Touch interactions work smoothly on mobile
- All interactive elements keyboard accessible
- Error messages are user-friendly

**Dependencies**: Phases 4-7

## Risk Analysis

| Risk | Impact | Mitigation |
|------|--------|------------|
| Better Auth session retrieval timing | Medium | Use useSession hook; handle loading state |
| API client JWT extraction failure | High | Graceful redirect to login on missing token |
| Long task titles breaking layout | Low | CSS truncation with tooltip on hover |

## Success Validation

Before marking complete, verify:
- [ ] All 9 user stories have passing acceptance scenarios
- [ ] Constitution Check passes (re-verify after implementation)
- [ ] All 38 functional requirements implemented
- [ ] All 7 success criteria met
- [ ] Responsive layout verified on 3 viewport sizes
