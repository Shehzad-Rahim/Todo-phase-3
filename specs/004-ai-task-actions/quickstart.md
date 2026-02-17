# Quickstart: AI-Powered Task Actions

**Feature**: 004-ai-task-actions
**Prerequisites**: Spec 001 (auth) and Spec 002 (task CRUD) fully implemented

## 1. Install Dependencies

```bash
cd backend
pip install openai>=1.40.0
```

Or add to `requirements.txt`:
```
openai>=1.40.0
```

## 2. Configure Environment

Add to `backend/.env`:
```env
OPENAI_API_KEY=sk-your-openai-api-key-here
OPENAI_MODEL=gpt-4o
```

## 3. Verify Setup

Start the backend:
```bash
cd backend
uvicorn app.main:app --reload
```

Check health:
```bash
curl http://localhost:8000/health
# Expected: {"status":"healthy"}
```

## 4. Test the AI Action Endpoint

### Get a JWT token first (via Better Auth / frontend login)

### Create a task via natural language:
```bash
curl -X POST http://localhost:8000/api/v1/ai/action \
  -H "Authorization: Bearer <YOUR_JWT>" \
  -H "Content-Type: application/json" \
  -d '{"message": "Create a task to finish the report tomorrow"}'
```

Expected response:
```json
{
  "reply": "I've created the task 'Finish the report tomorrow' for you.",
  "action": {
    "type": "create",
    "payload": {
      "task_id": null,
      "title": "Finish the report tomorrow",
      "description": null
    }
  }
}
```

### Complete a task:
```bash
curl -X POST http://localhost:8000/api/v1/ai/action \
  -H "Authorization: Bearer <YOUR_JWT>" \
  -H "Content-Type: application/json" \
  -d '{"message": "Mark task 550e8400-e29b-41d4-a716-446655440000 as done"}'
```

### Update a task:
```bash
curl -X POST http://localhost:8000/api/v1/ai/action \
  -H "Authorization: Bearer <YOUR_JWT>" \
  -H "Content-Type: application/json" \
  -d '{"message": "Rename task 550e8400-e29b-41d4-a716-446655440000 to Submit invoice"}'
```

### Conversational (no action):
```bash
curl -X POST http://localhost:8000/api/v1/ai/action \
  -H "Authorization: Bearer <YOUR_JWT>" \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello, what can you do?"}'
```

Expected response:
```json
{
  "reply": "Hello! I can help you create, update, and complete tasks. Just tell me what you need!",
  "action": {
    "type": null,
    "payload": null
  }
}
```

## 5. Verify Error Handling

### Missing JWT:
```bash
curl -X POST http://localhost:8000/api/v1/ai/action \
  -H "Content-Type: application/json" \
  -d '{"message": "Create a task"}'
# Expected: 401 Unauthorized
```

### Message too long:
```bash
# Send a message > 10,000 characters
# Expected: 400 Bad Request
```

## 6. Architecture Verification

The implementation MUST follow this request flow:

```
Client → Route Handler → JWT Auth → AI Service → Validation → Executor → DB
```

Verify that:
- [ ] `app/api/v1/ai.py` — route handler (orchestration only)
- [ ] `app/services/ai_service.py` — AI prompt construction + OpenAI call
- [ ] `app/services/ai_validator.py` — schema + ownership validation
- [ ] `app/services/ai_executor.py` — database operations via TaskService
- [ ] No AI logic exists inside route handlers
- [ ] No direct DB access from AI service
