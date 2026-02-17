# Research: Backend Task Management API

**Feature**: 002-task-crud-api
**Date**: 2026-02-05
**Status**: Complete

## Research Questions

### 1. SQLModel with Neon PostgreSQL Configuration

**Decision**: Use SQLModel with asyncpg driver for async PostgreSQL connections to Neon.

**Rationale**: SQLModel is the constitution-mandated ORM. Neon PostgreSQL works with standard PostgreSQL drivers. Using async for better performance with FastAPI.

**Configuration Pattern**:
```python
from sqlmodel import SQLModel, create_engine, Session
from sqlalchemy.pool import NullPool

# Neon requires NullPool for serverless connections
DATABASE_URL = "postgresql://user:pass@host/db?sslmode=require"

engine = create_engine(
    DATABASE_URL,
    poolclass=NullPool,  # Required for serverless
    echo=False,
)
```

**Alternatives Considered**:
- SQLAlchemy directly: Constitution mandates SQLModel
- Sync driver: Async provides better FastAPI integration

---

### 2. Session Management (Per-Request Lifecycle)

**Decision**: Use FastAPI dependency injection with `yield` for per-request sessions.

**Rationale**: Ensures proper session cleanup, follows FastAPI best practices.

**Implementation Pattern**:
```python
from sqlmodel import Session
from fastapi import Depends

def get_session():
    with Session(engine) as session:
        yield session

# Usage in routes
@router.get("/tasks")
async def get_tasks(session: Session = Depends(get_session)):
    # session is request-scoped
    pass
```

---

### 3. Task Model with UUID Primary Key

**Decision**: Use `uuid.uuid4` for ID generation with SQLModel's `Field` configuration.

**Rationale**: UUIDs prevent ID enumeration attacks and work well in distributed systems.

**Implementation Pattern**:
```python
import uuid
from datetime import datetime
from sqlmodel import SQLModel, Field

class Task(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    user_id: str = Field(index=True)
    title: str = Field(max_length=255)
    is_completed: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
```

---

### 4. Auto-Generated Timestamps

**Decision**: Use `default_factory` for `created_at`; update `updated_at` manually in service layer.

**Rationale**: SQLModel doesn't have built-in `onupdate`. Manual update in service layer is explicit and testable.

**Implementation Pattern**:
```python
from datetime import datetime

# On update
task.updated_at = datetime.utcnow()
session.add(task)
session.commit()
```

**Alternatives Considered**:
- Database triggers: Adds complexity, less portable
- SQLAlchemy `onupdate`: Not well-supported in SQLModel

---

### 5. Partial Updates (PATCH-Style)

**Decision**: Use Pydantic model with optional fields and `exclude_unset=True`.

**Rationale**: Only provided fields are updated; others remain unchanged.

**Implementation Pattern**:
```python
from pydantic import BaseModel
from typing import Optional

class TaskUpdate(BaseModel):
    title: Optional[str] = None

# In update endpoint
def update_task(task_id: uuid.UUID, task_update: TaskUpdate, session: Session):
    task = session.get(Task, task_id)
    update_data = task_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(task, key, value)
    task.updated_at = datetime.utcnow()
    session.add(task)
    session.commit()
    return task
```

---

### 6. Connection Pooling for Serverless

**Decision**: Use `NullPool` for Neon serverless connections.

**Rationale**: Neon manages connections server-side. Client-side pooling conflicts with serverless architecture.

**Configuration**:
```python
from sqlalchemy.pool import NullPool

engine = create_engine(
    DATABASE_URL,
    poolclass=NullPool,
    connect_args={"sslmode": "require"},
)
```

---

### 7. Task Service Layer Pattern

**Decision**: Create a `TaskService` class that encapsulates all task operations.

**Rationale**: Separates business logic from route handlers; enables testing and reuse.

**Implementation Pattern**:
```python
class TaskService:
    def __init__(self, session: Session, user_id: str):
        self.session = session
        self.user_id = user_id

    def list_tasks(self) -> list[Task]:
        statement = select(Task).where(Task.user_id == self.user_id)
        return self.session.exec(statement).all()

    def get_task(self, task_id: uuid.UUID) -> Task | None:
        statement = select(Task).where(
            Task.id == task_id,
            Task.user_id == self.user_id
        )
        return self.session.exec(statement).first()
```

---

## Technology Decisions Summary

| Component | Technology | Version |
|-----------|------------|---------|
| Backend Framework | FastAPI | 0.100+ |
| ORM | SQLModel | 0.0.14+ |
| Database | Neon PostgreSQL | Serverless |
| Database Driver | psycopg2 | 2.9+ |
| UUID Generation | Python uuid4 | stdlib |
| Validation | Pydantic | 2.x |

## Open Items

None - all research questions resolved.
