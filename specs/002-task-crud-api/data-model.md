# Data Model: Backend Task Management API

**Feature**: 002-task-crud-api
**Date**: 2026-02-05

## Overview

This feature defines the Task entity for the todo application. Tasks are user-scoped—each task belongs to exactly one user and can only be accessed by that user.

## Entities

### Task

| Attribute | Type | Description | Constraints |
|-----------|------|-------------|-------------|
| id | UUID | Unique task identifier | Primary key, auto-generated |
| user_id | string | Owner's user ID (from JWT `sub`) | Required, indexed, foreign key to user |
| title | string | Task description | Required, non-empty, max 255 characters |
| is_completed | boolean | Completion status | Default: false |
| created_at | datetime | Creation timestamp | Auto-set on creation, immutable |
| updated_at | datetime | Last modification timestamp | Auto-set, updated on any change |

**Notes**:
- `user_id` is indexed for efficient user-scoped queries
- `id` is UUID to prevent enumeration attacks
- Timestamps are in UTC

### Request/Response Models

#### TaskCreate (Input)

| Field | Type | Required | Constraints |
|-------|------|----------|-------------|
| title | string | Yes | 1-255 characters, non-empty |

#### TaskUpdate (Input)

| Field | Type | Required | Constraints |
|-------|------|----------|-------------|
| title | string | No | 1-255 characters if provided |

**Note**: Partial updates—only provided fields are modified.

#### TaskResponse (Output)

| Field | Type | Description |
|-------|------|-------------|
| id | UUID | Task identifier |
| user_id | string | Owner's user ID |
| title | string | Task description |
| is_completed | boolean | Completion status |
| created_at | datetime | ISO 8601 format |
| updated_at | datetime | ISO 8601 format |

## Relationships

```
┌─────────────┐         ┌─────────────┐
│    User     │ ──1:N── │    Task     │
│ (from Auth) │  owns   │  (this spec)│
└─────────────┘         └─────────────┘
      │                       │
      │                       │
   JWT `sub`              user_id
```

**User → Task**: One-to-many relationship. A user can have zero or many tasks. Each task belongs to exactly one user.

## Validation Rules

### Task Creation
- Title MUST be provided
- Title MUST NOT be empty (whitespace-only rejected)
- Title MUST NOT exceed 255 characters
- `user_id` is set from authenticated JWT `sub` claim (not from request body)

### Task Update
- Title (if provided) MUST NOT be empty
- Title (if provided) MUST NOT exceed 255 characters
- Only `title` field can be updated via PUT endpoint
- `is_completed` is updated only via dedicated toggle endpoint

### Task Deletion
- Task MUST exist
- Task MUST belong to authenticated user

### Completion Toggle
- Task MUST exist
- Task MUST belong to authenticated user
- `is_completed` flips from current value to opposite

## State Transitions

### Task Lifecycle

```
┌─────────────┐     create      ┌─────────────┐
│  (no task)  │ ──────────────▶ │   Created   │
└─────────────┘                 │ incomplete  │
                                └─────────────┘
                                      │
                        ┌─────────────┼─────────────┐
                        │             │             │
                     update        toggle        delete
                        │             │             │
                        ▼             ▼             ▼
                ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
                │   Updated   │ │  Completed  │ │  (deleted)  │
                └─────────────┘ └─────────────┘ └─────────────┘
                        │             │
                        │          toggle
                        │             │
                        │             ▼
                        │     ┌─────────────┐
                        └────▶│  Incomplete │
                              └─────────────┘
```

### Completion State

```
┌─────────────────┐     toggle      ┌─────────────────┐
│  is_completed   │ ◀─────────────▶ │  is_completed   │
│     = false     │                 │     = true      │
└─────────────────┘                 └─────────────────┘
```

## Database Schema (PostgreSQL)

```sql
CREATE TABLE task (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR NOT NULL,
    title VARCHAR(255) NOT NULL,
    is_completed BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_task_user_id ON task(user_id);
```

## Query Patterns

### All Queries MUST Be User-Scoped

```sql
-- List tasks (ALWAYS include user_id filter)
SELECT * FROM task WHERE user_id = :user_id;

-- Get single task (ALWAYS include user_id filter)
SELECT * FROM task WHERE id = :task_id AND user_id = :user_id;

-- Update task (ALWAYS include user_id filter)
UPDATE task SET title = :title, updated_at = NOW()
WHERE id = :task_id AND user_id = :user_id;

-- Delete task (ALWAYS include user_id filter)
DELETE FROM task WHERE id = :task_id AND user_id = :user_id;
```

**Critical**: Never query tasks without `user_id` filter. This is the core isolation mechanism.
