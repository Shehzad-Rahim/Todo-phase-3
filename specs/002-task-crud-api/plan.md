# Implementation Plan: Backend Task Management API

**Branch**: `002-task-crud-api` | **Date**: 2026-02-05 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/002-task-crud-api/spec.md`

## Summary

Implement a secure, user-scoped task management REST API using FastAPI, SQLModel, and Neon PostgreSQL. The API provides CRUD operations and completion toggling for todo tasks, with all operations enforcing user isolation through the authentication layer from Spec 1.

**Key Decisions**:
- SQLModel for ORM with Neon PostgreSQL
- UUID primary keys for tasks
- NullPool for serverless database connections
- Service layer pattern for business logic
- Partial updates via Pydantic models

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI, SQLModel, psycopg2-binary, Pydantic
**Storage**: Neon Serverless PostgreSQL
**Testing**: pytest
**Target Platform**: Linux server
**Project Type**: Web application (backend only for this spec)
**Performance Goals**: <500ms per operation
**Constraints**: Stateless backend, user isolation enforced
**Scale/Scope**: Single-tenant per user, unlimited tasks per user

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Verification |
|-----------|--------|--------------|
| I. User Isolation | ✅ PASS | All queries scoped by `user_id`; TaskService always filters by authenticated user |
| II. Stateless Authentication | ✅ PASS | Reuses Spec 1 JWT verification; no session storage |
| III. Single Source of Truth for Identity | ✅ PASS | `user_id` derived from JWT `sub` claim via `VerifiedUserId` dependency |
| IV. API Contract Stability | ✅ PASS | New endpoints follow REST conventions; no changes to existing auth endpoints |
| V. Spec-First Development | ✅ PASS | Implementation follows approved spec.md |

**Technology Compliance**:
| Constraint | Constitution | Plan | Status |
|------------|--------------|------|--------|
| Backend Framework | FastAPI | FastAPI | ✅ |
| ORM | SQLModel | SQLModel | ✅ |
| Database | Neon PostgreSQL | Neon PostgreSQL | ✅ |
| Architecture | Stateless REST | Stateless REST | ✅ |

## Project Structure

### Documentation (this feature)

```text
specs/002-task-crud-api/
├── spec.md              # Feature specification
├── plan.md              # This file
├── research.md          # Technology research findings
├── data-model.md        # Task entity definition
├── quickstart.md        # Setup and verification guide
├── contracts/
│   └── task-api.yaml    # OpenAPI contract for task endpoints
└── checklists/
    └── requirements.md  # Spec quality checklist
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app (update to include tasks router)
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py              # Settings (add DATABASE_URL)
│   │   └── database.py            # SQLModel engine and session (NEW)
│   ├── auth/
│   │   ├── __init__.py
│   │   └── dependencies.py        # JWT verification (from Spec 1)
│   ├── models/
│   │   ├── __init__.py            # (NEW)
│   │   └── task.py                # Task SQLModel (NEW)
│   ├── services/
│   │   ├── __init__.py            # (NEW)
│   │   └── task_service.py        # Task business logic (NEW)
│   └── api/
│       └── v1/
│           ├── __init__.py
│           ├── users.py           # Auth placeholder (from Spec 1)
│           └── tasks.py           # Task CRUD endpoints (NEW)
├── tests/
│   ├── conftest.py
│   └── test_tasks.py              # Task API tests (NEW)
└── requirements.txt               # (update with sqlmodel, psycopg2-binary)
```

**Structure Decision**: Extends existing backend structure from Spec 1. New modules for models, services, and database configuration.

## Complexity Tracking

> No violations requiring justification. Design adheres to constitution constraints.

## Implementation Phases

### Phase 1: Data Model Design

**Objective**: Define SQLModel Task schema with proper constraints.

**Tasks**:
1. Create `backend/app/models/__init__.py`
2. Create `backend/app/models/task.py` with Task SQLModel
3. Define fields: id (UUID), user_id (indexed), title (max 255), is_completed, timestamps

**Done when**:
- Task model enforces all constraints from spec
- Model can be imported without errors

### Phase 2: Database Integration

**Objective**: Configure Neon PostgreSQL connection with proper session handling.

**Tasks**:
1. Update `backend/app/core/config.py` to include DATABASE_URL
2. Create `backend/app/core/database.py` with engine and session factory
3. Use NullPool for serverless compatibility
4. Add table creation on app startup

**Done when**:
- Database connection works
- Tasks table is created
- Sessions are properly scoped per-request

### Phase 3: Service Layer

**Objective**: Implement TaskService with all CRUD operations.

**Tasks**:
1. Create `backend/app/services/__init__.py`
2. Create `backend/app/services/task_service.py`
3. Implement: list_tasks, get_task, create_task, update_task, delete_task, toggle_complete
4. All methods filter by user_id

**Done when**:
- All operations work correctly
- User isolation enforced at query level

### Phase 4: API Endpoints

**Objective**: Implement REST endpoints using TaskService.

**Tasks**:
1. Create `backend/app/api/v1/tasks.py` with router
2. Implement 6 endpoints per contract
3. Use VerifiedUserId dependency from Spec 1
4. Add proper HTTP status codes and error handling

**Done when**:
- All endpoints return correct responses
- Authorization enforced via dependencies

### Phase 5: Error Handling & Validation

**Objective**: Ensure consistent error responses.

**Tasks**:
1. Validate title length (1-255 characters)
2. Return 404 for non-existent tasks
3. Return 400 for validation errors
4. Integrate with existing 401/403 from auth layer

**Done when**:
- All error cases handled consistently
- No internal exceptions leak to clients

### Phase 6: Integration & Validation

**Objective**: Verify end-to-end functionality.

**Test Scenarios**:
| Scenario | Expected |
|----------|----------|
| Create task with valid title | 201 + task returned |
| Create task with empty title | 400 validation error |
| List own tasks | 200 + array of tasks |
| List other user's tasks | 403 Forbidden |
| Get own task | 200 + task |
| Get non-existent task | 404 Not Found |
| Update own task | 200 + updated task |
| Delete own task | 204 No Content |
| Toggle completion | 200 + task with toggled state |

**Done when**:
- All scenarios pass
- Data persists across restarts

## Risk Analysis

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Database connection issues | Medium | High | Use NullPool, document troubleshooting |
| User isolation bypass | Low | Critical | All queries via TaskService with user_id filter |
| Concurrent update conflicts | Low | Low | Last-write-wins (acceptable per spec) |

## Dependencies

- Spec 1 (Cross-Service Authentication) - provides `VerifiedUserId` dependency
- Neon PostgreSQL database configured
- DATABASE_URL environment variable set

## Next Steps

After this plan is approved:
1. Run `/sp.tasks` to generate implementation tasks
2. Execute tasks in phase order
3. Run verification tests per Phase 6
