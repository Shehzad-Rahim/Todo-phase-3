# Tasks: Frontend Todo Application

**Input**: Design documents from `/specs/003-frontend-todo/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/frontend-api-usage.md

**Tests**: Not requested in specification - implementation tasks only.

**Organization**: Tasks grouped by user story for independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1-US9)
- Paths relative to `frontend/` directory

## User Story Mapping

| ID | User Story | Priority | Status |
|----|------------|----------|--------|
| US1 | User Registration | P1 | ✅ Complete (Spec 1) |
| US2 | User Sign-In | P1 | ✅ Complete (Spec 1) |
| US3 | View Task List | P1 | ✅ Complete |
| US4 | Create a New Task | P1 | ✅ Complete |
| US5 | Toggle Task Completion | P1 | ✅ Complete |
| US6 | Edit a Task | P2 | ✅ Complete |
| US7 | Delete a Task | P2 | ✅ Complete |
| US8 | Protected Route Access | P1 | ✅ Complete |
| US9 | User Sign-Out | P2 | ✅ Complete |

---

## Phase 1: Setup

**Purpose**: Project structure and shared types

- [x] T001 [P] Create TypeScript types for Task entities in `frontend/types/task.ts`
- [x] T002 [P] Create shared UI Button component in `frontend/components/ui/button.tsx`
- [x] T003 [P] Create LoadingSpinner component in `frontend/components/ui/loading-spinner.tsx`
- [x] T004 [P] Create ErrorMessage component in `frontend/components/ui/error-message.tsx`

---

## Phase 2: Foundational (US8 - Protected Route Access) 🔒

**Purpose**: Core infrastructure that MUST be complete before task UI can be implemented

**⚠️ CRITICAL**: No task UI work can begin until this phase is complete

**Goal**: Unauthenticated users are redirected to sign-in; authenticated users can access task pages

**Independent Test**: Navigate to `/tasks` without signing in - should redirect to `/login`

- [x] T005 Create Next.js middleware for route protection in `frontend/middleware.ts`
- [x] T006 Configure protected routes (`/tasks`) redirect to `/login` when unauthenticated
- [x] T007 Configure auth routes (`/login`, `/signup`) redirect to `/tasks` when authenticated
- [x] T008 Update home page (`frontend/app/page.tsx`) to redirect based on auth state
- [x] T009 Add PATCH method to API client in `frontend/lib/api-client.ts`
- [x] T010 Create Task API methods module in `frontend/lib/tasks.ts`
- [x] T011 Add error message utility function `getErrorMessage()` in `frontend/lib/errors.ts`

**Checkpoint**: Foundation ready - protected routing works, API layer ready ✅

---

## Phase 3: User Story 3 - View Task List (Priority: P1) 🎯 MVP

**Goal**: Authenticated users can see all their tasks with proper loading/error/empty states

**Independent Test**: Sign in, navigate to `/tasks`, verify task list displays (or empty state if no tasks)

### Implementation

- [x] T012 [P] [US3] Create tasks page route in `frontend/app/tasks/page.tsx`
- [x] T013 [P] [US3] Create tasks loading page in `frontend/app/tasks/loading.tsx`
- [x] T014 [P] [US3] Create useTasks hook for data fetching in `frontend/hooks/use-tasks.ts`
- [x] T015 [US3] Create TaskList container component in `frontend/components/tasks/task-list.tsx`
- [x] T016 [US3] Create TaskItem component (read-only) in `frontend/components/tasks/task-item.tsx`
- [x] T017 [US3] Create EmptyState component in `frontend/components/tasks/empty-state.tsx`
- [x] T018 [US3] Add loading state to TaskList (show LoadingSpinner during fetch)
- [x] T019 [US3] Add error state to TaskList with retry option

**Checkpoint**: Users can view their task list - MVP complete ✅

---

## Phase 4: User Story 4 - Create a New Task (Priority: P1)

**Goal**: Users can add new tasks with validation and feedback

**Independent Test**: Create a task with title "Test task", verify it appears in list

### Implementation

- [x] T020 [P] [US4] Create TaskForm component in `frontend/components/tasks/task-form.tsx`
- [x] T021 [US4] Implement client-side validation (non-empty, max 255 chars) in TaskForm
- [x] T022 [US4] Add loading state to TaskForm (disable button during submission)
- [x] T023 [US4] Add TaskForm to tasks page above task list
- [x] T024 [US4] Implement form submission with API call and list refresh
- [x] T025 [US4] Add error handling - preserve form data on failure, show error message

**Checkpoint**: Users can create tasks - core creation flow complete ✅

---

## Phase 5: User Story 5 - Toggle Task Completion (Priority: P1)

**Goal**: Users can mark tasks complete/incomplete with visual feedback

**Independent Test**: Click checkbox on incomplete task, verify it shows as completed

### Implementation

- [x] T026 [US5] Add checkbox/toggle to TaskItem component
- [x] T027 [US5] Add visual distinction for completed tasks (strikethrough, dimmed)
- [x] T028 [US5] Implement toggle API call in TaskItem on checkbox click
- [x] T029 [US5] Add per-item loading state during toggle operation
- [x] T030 [US5] Add error handling - revert state on failure, show error message

**Checkpoint**: Users can toggle completion - core todo workflow complete ✅

---

## Phase 6: User Story 9 - User Sign-Out (Priority: P2)

**Goal**: Users can sign out and be redirected to login

**Independent Test**: Click sign out, verify redirect to `/login` and cannot access `/tasks`

### Implementation

- [x] T031 [P] [US9] Create sign-out button component in `frontend/components/auth/sign-out-button.tsx`
- [x] T032 [US9] Add sign-out button to tasks page header/navigation
- [x] T033 [US9] Implement sign-out logic using Better Auth signOut()
- [x] T034 [US9] Add redirect to `/login` after successful sign-out

**Checkpoint**: Users can sign out - session management complete ✅

---

## Phase 7: User Story 6 - Edit a Task (Priority: P2)

**Goal**: Users can edit task titles inline with validation

**Independent Test**: Double-click task, edit title, press Enter, verify title updated

### Implementation

- [x] T035 [US6] Add edit mode state to TaskItem component
- [x] T036 [US6] Add edit button/trigger to TaskItem (click or double-click)
- [x] T037 [US6] Implement inline input field when in edit mode
- [x] T038 [US6] Add save (Enter/blur) and cancel (Escape) handlers
- [x] T039 [US6] Implement update API call with validation
- [x] T040 [US6] Add error handling - keep edit mode on failure, show error

**Checkpoint**: Users can edit tasks - full update flow complete ✅

---

## Phase 8: User Story 7 - Delete a Task (Priority: P2)

**Goal**: Users can delete tasks with confirmation dialog

**Independent Test**: Click delete, confirm, verify task removed from list

### Implementation

- [x] T041 [P] [US7] Create DeleteConfirmation component in `frontend/components/tasks/delete-confirmation.tsx`
- [x] T042 [US7] Add delete button to TaskItem component
- [x] T043 [US7] Show DeleteConfirmation dialog on delete click
- [x] T044 [US7] Implement delete API call on confirmation
- [x] T045 [US7] Add cancel handler to dismiss confirmation
- [x] T046 [US7] Add error handling - show error message on failure, keep task

**Checkpoint**: Users can delete tasks - full CRUD complete ✅

---

## Phase 9: Polish & Responsiveness

**Purpose**: Cross-cutting concerns and responsive layout

- [x] T047 [P] Add responsive styles to TaskList for mobile (320px)
- [x] T048 [P] Add responsive styles for tablet (768px) and desktop (1024px+)
- [x] T049 Ensure touch targets are at least 44x44px on mobile
- [x] T050 Add keyboard navigation support (Tab, Enter, Escape)
- [x] T051 Add focus states for accessibility
- [x] T052 Polish error messages for user-friendliness
- [x] T053 Add title truncation with ellipsis for long titles
- [ ] T054 Run quickstart.md validation checklist

---

## Implementation Summary

**Completed**: 53/54 tasks (98%)
**Remaining**: T054 (validation checklist - manual step)

### Files Created

| File | Purpose |
|------|---------|
| `frontend/types/task.ts` | TypeScript types for Task entities |
| `frontend/components/ui/button.tsx` | Reusable Button component |
| `frontend/components/ui/loading-spinner.tsx` | Loading indicator |
| `frontend/components/ui/error-message.tsx` | Error display with retry |
| `frontend/middleware.ts` | Route protection middleware |
| `frontend/lib/tasks.ts` | Task API methods |
| `frontend/lib/errors.ts` | Error handling utilities |
| `frontend/app/tasks/page.tsx` | Tasks page |
| `frontend/app/tasks/loading.tsx` | Tasks loading state |
| `frontend/hooks/use-tasks.ts` | Task data fetching hook |
| `frontend/components/tasks/task-list.tsx` | Task list container |
| `frontend/components/tasks/task-item.tsx` | Individual task row |
| `frontend/components/tasks/task-form.tsx` | Task creation form |
| `frontend/components/tasks/empty-state.tsx` | Empty state message |
| `frontend/components/tasks/delete-confirmation.tsx` | Delete confirmation |
| `frontend/components/auth/sign-out-button.tsx` | Sign out button |

### Files Modified

| File | Change |
|------|--------|
| `frontend/lib/api-client.ts` | Added PATCH method |
| `frontend/app/page.tsx` | Added auth-based redirect |

---

## Dependencies & Execution Order

### Phase Dependencies

```
Phase 1 (Setup) ─────────────────────────────────────────┐
                                                         │
Phase 2 (Foundational/US8) ──────────────────────────────┤
         │                                               │
         │ BLOCKS ALL BELOW                              │
         ▼                                               │
Phase 3 (US3: View List) ◄──── MVP ─────────────────────┤
         │                                               │
         ▼                                               │
Phase 4 (US4: Create) ──────────────────────────────────┤
         │                                               │
         ▼                                               │
Phase 5 (US5: Toggle) ──────────────────────────────────┤
         │                                               │
         │ P1 Stories Complete                           │
         ├──────────────────────────────────────────────┤
         │                                               │
         ▼                                               │
Phase 6 (US9: Sign-Out) ────────────────────────────────┤
         │                                               │
Phase 7 (US6: Edit) ◄─── Can run parallel ──────────────┤
         │                                               │
Phase 8 (US7: Delete) ◄─── Can run parallel ────────────┤
         │                                               │
         ▼                                               │
Phase 9 (Polish) ───────────────────────────────────────┘
```

All phases complete ✅
