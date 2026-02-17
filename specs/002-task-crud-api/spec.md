# Feature Specification: Backend Task Management API

**Feature Branch**: `002-task-crud-api`
**Created**: 2026-02-05
**Status**: Ready
**Input**: RESTful backend service for authenticated users to manage todo tasks with strict user ownership enforcement.

## Problem Statement

Implement a backend API that allows authenticated users to create, read, update, delete, and complete todo tasks. The system must strictly enforce user ownership—users can only access and modify their own tasks. This feature builds on the authentication system from Spec 1.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a New Task (Priority: P1)

An authenticated user wants to create a new task to track something they need to do.

**Why this priority**: Task creation is the foundational capability—without it, the todo system has no purpose.

**Independent Test**: Authenticate, send POST request with task title, verify task is created and returned with correct user ownership.

**Acceptance Scenarios**:

1. **Given** an authenticated user, **When** they submit a valid task title, **Then** a new task is created with their user ID, `is_completed` set to false, and timestamps populated.
2. **Given** an authenticated user, **When** they submit an empty or missing title, **Then** the request fails with a validation error.
3. **Given** a user attempting to create a task under another user's ID, **When** the request is processed, **Then** it is rejected with 403 Forbidden.

---

### User Story 2 - View All My Tasks (Priority: P1)

An authenticated user wants to see all their tasks in one place.

**Why this priority**: Users need to view their tasks to know what they need to do.

**Independent Test**: Authenticate, request task list, verify only the authenticated user's tasks are returned.

**Acceptance Scenarios**:

1. **Given** an authenticated user with 5 tasks, **When** they request their task list, **Then** exactly 5 tasks are returned, all belonging to them.
2. **Given** an authenticated user with no tasks, **When** they request their task list, **Then** an empty list is returned.
3. **Given** a user requesting another user's tasks, **When** the request is processed, **Then** it is rejected with 403 Forbidden.

---

### User Story 3 - View a Specific Task (Priority: P2)

An authenticated user wants to view the details of a specific task.

**Why this priority**: Detail view is useful but secondary to listing all tasks.

**Independent Test**: Authenticate, request a specific task by ID, verify correct task details are returned.

**Acceptance Scenarios**:

1. **Given** an authenticated user and an existing task they own, **When** they request that task, **Then** the full task details are returned.
2. **Given** an authenticated user, **When** they request a task that doesn't exist, **Then** a 404 Not Found error is returned.
3. **Given** an authenticated user, **When** they request a task owned by another user, **Then** a 403 Forbidden error is returned.

---

### User Story 4 - Update a Task (Priority: P2)

An authenticated user wants to modify the title of an existing task.

**Why this priority**: Users need to correct mistakes or update task descriptions.

**Independent Test**: Authenticate, update a task's title, verify the change is persisted.

**Acceptance Scenarios**:

1. **Given** an authenticated user and an existing task they own, **When** they update the title, **Then** the task is updated and the `updated_at` timestamp changes.
2. **Given** an authenticated user, **When** they try to update a task they don't own, **Then** a 403 Forbidden error is returned.
3. **Given** an authenticated user, **When** they try to update a non-existent task, **Then** a 404 Not Found error is returned.
4. **Given** an authenticated user, **When** they submit an invalid update (empty title), **Then** a validation error is returned.

---

### User Story 5 - Delete a Task (Priority: P2)

An authenticated user wants to remove a task they no longer need.

**Why this priority**: Users should be able to clean up their task list.

**Independent Test**: Authenticate, delete a task, verify it no longer appears in task list.

**Acceptance Scenarios**:

1. **Given** an authenticated user and an existing task they own, **When** they delete it, **Then** the task is permanently removed.
2. **Given** an authenticated user, **When** they try to delete a task they don't own, **Then** a 403 Forbidden error is returned.
3. **Given** an authenticated user, **When** they try to delete a non-existent task, **Then** a 404 Not Found error is returned.

---

### User Story 6 - Mark Task as Complete/Incomplete (Priority: P1)

An authenticated user wants to mark a task as done or revert it to incomplete.

**Why this priority**: Completion tracking is core to a todo application.

**Independent Test**: Authenticate, toggle a task's completion status, verify the state changes.

**Acceptance Scenarios**:

1. **Given** an authenticated user and an incomplete task, **When** they mark it complete, **Then** `is_completed` becomes true and `updated_at` changes.
2. **Given** an authenticated user and a completed task, **When** they mark it incomplete, **Then** `is_completed` becomes false and `updated_at` changes.
3. **Given** an authenticated user, **When** they try to toggle a task they don't own, **Then** a 403 Forbidden error is returned.

---

### Edge Cases

- What happens when a task ID format is invalid? → Return 400 Bad Request with validation error.
- What happens when the database is unavailable? → Return 503 Service Unavailable.
- What happens when the title exceeds maximum length? → Return 400 Bad Request with validation error.
- What happens when concurrent updates occur on the same task? → Last write wins (no optimistic locking required).

## Requirements *(mandatory)*

### Functional Requirements

**Task Model**
- **FR-001**: Each task MUST have a unique identifier (UUID format).
- **FR-002**: Each task MUST be associated with exactly one user (via `user_id`).
- **FR-003**: Each task MUST have a title field that is required and non-empty.
- **FR-004**: Each task MUST have an `is_completed` boolean field defaulting to false.
- **FR-005**: Each task MUST have `created_at` and `updated_at` timestamps.
- **FR-006**: Task title MUST be limited to 255 characters.

**Task Creation**
- **FR-007**: System MUST create tasks under the authenticated user's ID only.
- **FR-008**: System MUST set `is_completed` to false on creation.
- **FR-009**: System MUST auto-populate `created_at` and `updated_at` on creation.

**Task Retrieval**
- **FR-010**: System MUST return only tasks belonging to the authenticated user.
- **FR-011**: System MUST scope all database queries by the authenticated user's ID.

**Task Update**
- **FR-012**: System MUST support partial updates (only changed fields required).
- **FR-013**: System MUST update `updated_at` timestamp on any modification.
- **FR-014**: System MUST validate that the task belongs to the authenticated user before update.

**Task Deletion**
- **FR-015**: System MUST permanently remove the task from the database.
- **FR-016**: System MUST validate that the task belongs to the authenticated user before deletion.

**Completion Toggle**
- **FR-017**: System MUST toggle `is_completed` between true and false.
- **FR-018**: System MUST update `updated_at` when toggling completion.

**Authorization**
- **FR-019**: All endpoints MUST require a valid JWT (from Spec 1 auth system).
- **FR-020**: All endpoints MUST validate that `{user_id}` path parameter matches JWT `sub` claim.
- **FR-021**: Cross-user access attempts MUST return 403 Forbidden.
- **FR-022**: Invalid or missing tokens MUST return 401 Unauthorized.

**Error Handling**
- **FR-023**: Non-existent tasks MUST return 404 Not Found.
- **FR-024**: Validation errors MUST return 400 Bad Request with descriptive messages.

### Non-Functional Requirements

- **NFR-001**: Backend MUST remain stateless—no session storage.
- **NFR-002**: Task data MUST persist in the database across server restarts.
- **NFR-003**: Error responses MUST be consistent and predictable.
- **NFR-004**: All database operations MUST be scoped by user ID for isolation.

### Key Entities

- **Task**: A todo item belonging to a user. Attributes: `id` (UUID), `user_id` (string), `title` (string), `is_completed` (boolean), `created_at` (datetime), `updated_at` (datetime).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Authenticated users can create, view, update, delete, and complete their tasks.
- **SC-002**: 100% of cross-user access attempts are blocked with 403 Forbidden.
- **SC-003**: Task operations complete in under 500ms for typical payloads.
- **SC-004**: Data persists correctly—tasks survive server restarts.
- **SC-005**: All 6 API endpoints function according to their contract.
- **SC-006**: Error responses include meaningful messages for debugging.

## Scope

### In Scope

- Task database schema and model
- CRUD API endpoints (create, read list, read single, update, delete)
- Completion toggle endpoint
- Ownership enforcement on all operations
- Integration with Spec 1 authentication

### Out of Scope

- Frontend UI for tasks
- Authentication implementation (uses Spec 1)
- Pagination, search, or filtering
- Soft deletes or task history
- Due dates, priorities, or categories
- Task sharing or collaboration

## Assumptions

- Authentication system from Spec 1 is fully implemented and operational.
- `user_id` is a string matching the JWT `sub` claim format.
- Task IDs will be UUIDs generated server-side.
- Title is required on creation (assumption based on standard todo patterns).

## Dependencies

- Spec 1 (Cross-Service Authentication) must be complete.
- Database connection must be configured.
- JWT verification dependencies (`get_current_user_id`, `verify_user_ownership`) are available.

## Resolved Questions

The following questions were clarified during specification:

1. **Maximum title length**: 255 characters
2. **Update strategy**: Partial updates (only changed fields required)
