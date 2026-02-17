# Quickstart: Backend Task Management API

**Feature**: 002-task-crud-api
**Date**: 2026-02-05

## Prerequisites

- Python 3.11+
- Neon PostgreSQL database
- Spec 1 (Cross-Service Authentication) implemented
- Environment variables configured

## Environment Setup

Update `backend/.env` with database URL:

```bash
# Existing from Spec 1
BETTER_AUTH_SECRET=your-256-bit-secret-here

# New for Spec 2
DATABASE_URL=postgresql://user:password@ep-xxxx.region.neon.tech/dbname?sslmode=require
```

## Installation

Add new dependencies to `backend/requirements.txt`:

```bash
# Existing
fastapi>=0.100.0
uvicorn[standard]>=0.23.0
pyjwt[crypto]>=2.8.0
python-dotenv>=1.0.0
pydantic-settings>=2.0.0

# New for Spec 2
sqlmodel>=0.0.14
psycopg2-binary>=2.9.9
```

Install:
```bash
cd backend
pip install -r requirements.txt
```

## Database Setup

### 1. Create Database Connection

```python
# backend/app/core/database.py
from sqlmodel import create_engine, Session, SQLModel
from sqlalchemy.pool import NullPool
from app.core.config import settings

engine = create_engine(
    settings.database_url,
    poolclass=NullPool,  # Required for Neon serverless
    echo=False,
)

def get_session():
    with Session(engine) as session:
        yield session

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)
```

### 2. Define Task Model

```python
# backend/app/models/task.py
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

### 3. Create Task Service

```python
# backend/app/services/task_service.py
import uuid
from datetime import datetime
from sqlmodel import Session, select
from app.models.task import Task

class TaskService:
    def __init__(self, session: Session, user_id: str):
        self.session = session
        self.user_id = user_id

    def list_tasks(self) -> list[Task]:
        statement = select(Task).where(Task.user_id == self.user_id)
        return list(self.session.exec(statement).all())

    def get_task(self, task_id: uuid.UUID) -> Task | None:
        statement = select(Task).where(
            Task.id == task_id,
            Task.user_id == self.user_id
        )
        return self.session.exec(statement).first()

    def create_task(self, title: str) -> Task:
        task = Task(user_id=self.user_id, title=title)
        self.session.add(task)
        self.session.commit()
        self.session.refresh(task)
        return task

    def update_task(self, task_id: uuid.UUID, title: str) -> Task | None:
        task = self.get_task(task_id)
        if not task:
            return None
        task.title = title
        task.updated_at = datetime.utcnow()
        self.session.add(task)
        self.session.commit()
        self.session.refresh(task)
        return task

    def delete_task(self, task_id: uuid.UUID) -> bool:
        task = self.get_task(task_id)
        if not task:
            return False
        self.session.delete(task)
        self.session.commit()
        return True

    def toggle_complete(self, task_id: uuid.UUID) -> Task | None:
        task = self.get_task(task_id)
        if not task:
            return None
        task.is_completed = not task.is_completed
        task.updated_at = datetime.utcnow()
        self.session.add(task)
        self.session.commit()
        self.session.refresh(task)
        return task
```

### 4. Create Task Router

```python
# backend/app/api/v1/tasks.py
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session
from pydantic import BaseModel, Field

from app.core.database import get_session
from app.auth.dependencies import VerifiedUserId
from app.models.task import Task
from app.services.task_service import TaskService

router = APIRouter(prefix="/users/{user_id}/tasks", tags=["tasks"])

class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)

class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)

@router.get("")
def list_tasks(
    verified_user: VerifiedUserId,
    session: Session = Depends(get_session)
):
    service = TaskService(session, verified_user)
    return {"tasks": service.list_tasks()}

@router.post("", status_code=status.HTTP_201_CREATED)
def create_task(
    task_data: TaskCreate,
    verified_user: VerifiedUserId,
    session: Session = Depends(get_session)
):
    service = TaskService(session, verified_user)
    return service.create_task(task_data.title)

@router.get("/{task_id}")
def get_task(
    task_id: uuid.UUID,
    verified_user: VerifiedUserId,
    session: Session = Depends(get_session)
):
    service = TaskService(session, verified_user)
    task = service.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@router.put("/{task_id}")
def update_task(
    task_id: uuid.UUID,
    task_data: TaskUpdate,
    verified_user: VerifiedUserId,
    session: Session = Depends(get_session)
):
    if task_data.title is None:
        raise HTTPException(status_code=400, detail="No update data provided")
    service = TaskService(session, verified_user)
    task = service.update_task(task_id, task_data.title)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: uuid.UUID,
    verified_user: VerifiedUserId,
    session: Session = Depends(get_session)
):
    service = TaskService(session, verified_user)
    if not service.delete_task(task_id):
        raise HTTPException(status_code=404, detail="Task not found")

@router.patch("/{task_id}/complete")
def toggle_complete(
    task_id: uuid.UUID,
    verified_user: VerifiedUserId,
    session: Session = Depends(get_session)
):
    service = TaskService(session, verified_user)
    task = service.toggle_complete(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task
```

## Verification Steps

### 1. Start the Backend

```bash
cd backend
uvicorn app.main:app --reload
```

### 2. Initialize Database Tables

On first run, tables are created automatically via `create_db_and_tables()` in app startup.

### 3. Test API Endpoints

```bash
# Get a valid JWT first (via Spec 1 auth flow)
TOKEN="your-jwt-token"
USER_ID="your-user-id"

# Create a task
curl -X POST "http://localhost:8000/api/v1/users/$USER_ID/tasks" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title": "Buy groceries"}'

# List tasks
curl "http://localhost:8000/api/v1/users/$USER_ID/tasks" \
  -H "Authorization: Bearer $TOKEN"

# Get single task
curl "http://localhost:8000/api/v1/users/$USER_ID/tasks/{task_id}" \
  -H "Authorization: Bearer $TOKEN"

# Update task
curl -X PUT "http://localhost:8000/api/v1/users/$USER_ID/tasks/{task_id}" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title": "Buy groceries and milk"}'

# Toggle completion
curl -X PATCH "http://localhost:8000/api/v1/users/$USER_ID/tasks/{task_id}/complete" \
  -H "Authorization: Bearer $TOKEN"

# Delete task
curl -X DELETE "http://localhost:8000/api/v1/users/$USER_ID/tasks/{task_id}" \
  -H "Authorization: Bearer $TOKEN"
```

### 4. Test Authorization

```bash
# Try accessing another user's tasks (should return 403)
curl "http://localhost:8000/api/v1/users/other-user-id/tasks" \
  -H "Authorization: Bearer $TOKEN"
# Expected: {"detail": "Not authorized to access this resource"}

# Try without token (should return 401)
curl "http://localhost:8000/api/v1/users/$USER_ID/tasks"
# Expected: {"detail": "Could not validate credentials"}
```

## Troubleshooting

| Issue | Cause | Solution |
|-------|-------|----------|
| Connection refused | Database URL incorrect | Verify `DATABASE_URL` format and credentials |
| SSL error | Missing sslmode | Add `?sslmode=require` to DATABASE_URL |
| 404 on task | Task doesn't exist for user | Verify task_id and user ownership |
| 403 on all requests | User ID mismatch | Ensure path user_id matches JWT sub claim |
