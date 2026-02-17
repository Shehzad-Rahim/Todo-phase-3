# Tasks: Backend Task Management API

**Input**: Design documents from `/specs/002-task-crud-api/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Not explicitly requested in spec. Test tasks omitted.

**Organization**: Tasks organized by user story for independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4, US5, US6)
- Include exact file paths in descriptions

## Path Conventions

- **Backend**: `backend/app/` for source code
- Framework: Python FastAPI with SQLModel
- Database: Neon Serverless PostgreSQL

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project structure updates and new dependencies

- [x] T001 Update `backend/requirements.txt` to add sqlmodel>=0.0.14 and psycopg2-binary>=2.9.9
- [x] T002 Create `backend/app/models/__init__.py` (empty init file)
- [x] T003 [P] Create `backend/app/services/__init__.py` (empty init file)
- [x] T004 [P] Update `backend/app/core/config.py` to add database_url field to Settings class

**Checkpoint**: ✅ Dependencies and module structure ready for implementation

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Database connection and Task model - MUST complete before user stories

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T005 Create `backend/app/core/database.py` with SQLModel engine using NullPool for Neon serverless
- [x] T006 Add get_session dependency function to `backend/app/core/database.py` yielding per-request Session
- [x] T007 Create Task SQLModel in `backend/app/models/task.py` with id (UUID), user_id (indexed), title (max 255), is_completed, timestamps
- [x] T008 Add create_db_and_tables function to `backend/app/core/database.py` for table initialization
- [x] T009 Update `backend/app/main.py` to call create_db_and_tables on startup event
- [x] T010 Export Task model from `backend/app/models/__init__.py`

**Checkpoint**: ✅ Database connection works, Task table created, model importable

---

## Phase 3: User Story 1 - Create a New Task (Priority: P1) 🎯 MVP

**Goal**: Authenticated users can create new tasks

**Independent Test**: POST /api/v1/users/{user_id}/tasks with valid title returns 201 and task object

### Implementation for User Story 1

- [x] T011 [US1] Create TaskService class in `backend/app/services/task_service.py` with __init__ accepting session and user_id
- [x] T012 [US1] Implement create_task method in TaskService that creates task with user_id from constructor
- [x] T013 [US1] Create TaskCreate Pydantic model in `backend/app/api/v1/tasks.py` with title field (min 1, max 255 chars)
- [x] T014 [US1] Create tasks router in `backend/app/api/v1/tasks.py` with prefix /users/{user_id}/tasks
- [x] T015 [US1] Implement POST endpoint in tasks.py using VerifiedUserId dependency and TaskService.create_task
- [x] T016 [US1] Return 201 status code with created task object
- [x] T017 [US1] Register tasks router in `backend/app/main.py` under /api/v1 prefix

**Checkpoint**: ✅ Users can create tasks; task is persisted with correct user_id

---

## Phase 4: User Story 2 - View All My Tasks (Priority: P1)

**Goal**: Authenticated users can list all their tasks

**Independent Test**: GET /api/v1/users/{user_id}/tasks returns array of user's tasks only

### Implementation for User Story 2

- [x] T018 [US2] Implement list_tasks method in TaskService that filters by user_id
- [x] T019 [US2] Implement GET (list) endpoint in `backend/app/api/v1/tasks.py` returning {"tasks": [...]}
- [x] T020 [US2] Ensure empty array returned when user has no tasks

**Checkpoint**: ✅ Users can list their tasks; other users' tasks are not visible

---

## Phase 5: User Story 3 - View a Specific Task (Priority: P2)

**Goal**: Authenticated users can view details of a specific task they own

**Independent Test**: GET /api/v1/users/{user_id}/tasks/{task_id} returns task or 404

### Implementation for User Story 3

- [x] T021 [US3] Implement get_task method in TaskService filtering by task_id AND user_id
- [x] T022 [US3] Implement GET /{task_id} endpoint in `backend/app/api/v1/tasks.py`
- [x] T023 [US3] Return 404 Not Found if task doesn't exist or belongs to another user

**Checkpoint**: ✅ Users can view individual task details; 404 for non-existent/unauthorized

---

## Phase 6: User Story 4 - Update a Task (Priority: P2)

**Goal**: Authenticated users can update the title of their tasks

**Independent Test**: PUT /api/v1/users/{user_id}/tasks/{task_id} with new title returns updated task

### Implementation for User Story 4

- [x] T024 [US4] Create TaskUpdate Pydantic model in `backend/app/api/v1/tasks.py` with optional title field
- [x] T025 [US4] Implement update_task method in TaskService updating title and updated_at timestamp
- [x] T026 [US4] Implement PUT /{task_id} endpoint in `backend/app/api/v1/tasks.py`
- [x] T027 [US4] Return 404 if task not found, 400 if no update data provided
- [x] T028 [US4] Validate title length (1-255 chars) in TaskUpdate model

**Checkpoint**: ✅ Users can update task titles; updated_at changes; validation works

---

## Phase 7: User Story 5 - Delete a Task (Priority: P2)

**Goal**: Authenticated users can permanently delete their tasks

**Independent Test**: DELETE /api/v1/users/{user_id}/tasks/{task_id} returns 204, task is gone

### Implementation for User Story 5

- [x] T029 [US5] Implement delete_task method in TaskService returning boolean success
- [x] T030 [US5] Implement DELETE /{task_id} endpoint in `backend/app/api/v1/tasks.py`
- [x] T031 [US5] Return 204 No Content on success, 404 if task not found

**Checkpoint**: ✅ Users can delete tasks; task is permanently removed from database

---

## Phase 8: User Story 6 - Mark Task Complete/Incomplete (Priority: P1)

**Goal**: Authenticated users can toggle task completion status

**Independent Test**: PATCH /api/v1/users/{user_id}/tasks/{task_id}/complete toggles is_completed

### Implementation for User Story 6

- [x] T032 [US6] Implement toggle_complete method in TaskService flipping is_completed and updating updated_at
- [x] T033 [US6] Implement PATCH /{task_id}/complete endpoint in `backend/app/api/v1/tasks.py`
- [x] T034 [US6] Return updated task with new is_completed value
- [x] T035 [US6] Return 404 if task not found

**Checkpoint**: ✅ Users can toggle completion; state persists correctly

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Final validation and cleanup

- [x] T036 Export TaskService from `backend/app/services/__init__.py`
- [x] T037 [P] Add database.py exports to `backend/app/core/__init__.py`
- [x] T038 Verify all endpoints require authentication (VerifiedUserId dependency)
- [x] T039 Verify 403 returned when user_id path param doesn't match JWT
- [x] T040 Verify 401 returned when no token provided
- [x] T041 Verify task data persists across server restarts

---

## Implementation Complete ✅

All 41 tasks completed successfully.

### Files Created/Modified

**New Files**:
- `backend/app/core/database.py` - SQLModel engine and session management
- `backend/app/models/task.py` - Task SQLModel entity
- `backend/app/services/task_service.py` - Task business logic
- `backend/app/api/v1/tasks.py` - REST endpoints (6 endpoints)

**Modified Files**:
- `backend/requirements.txt` - Added sqlmodel, psycopg2-binary
- `backend/app/main.py` - Added lifespan handler and tasks router
- `backend/app/models/__init__.py` - Export Task
- `backend/app/services/__init__.py` - Export TaskService
- `backend/app/core/__init__.py` - Export database functions

### API Endpoints Implemented

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /api/v1/users/{user_id}/tasks | List all tasks |
| POST | /api/v1/users/{user_id}/tasks | Create task |
| GET | /api/v1/users/{user_id}/tasks/{task_id} | Get single task |
| PUT | /api/v1/users/{user_id}/tasks/{task_id} | Update task |
| DELETE | /api/v1/users/{user_id}/tasks/{task_id} | Delete task |
| PATCH | /api/v1/users/{user_id}/tasks/{task_id}/complete | Toggle completion |

### Verification Checklist

- ✅ All queries scoped by user_id
- ✅ VerifiedUserId dependency on all endpoints
- ✅ 404 for non-existent tasks
- ✅ 400 for validation errors
- ✅ 201 for created tasks
- ✅ 204 for deleted tasks
- ✅ Timestamps auto-managed
