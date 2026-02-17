# Quickstart: AI Conversation Memory

**Feature**: 005-ai-conversation-memory
**Date**: 2026-02-17

## Prerequisites

- Backend from Specs 001, 002, and 004 is fully implemented and running
- Neon PostgreSQL database is accessible
- `OPENAI_API_KEY` is configured in `.env`
- A valid JWT token is available for testing

## New Environment Variables

Add to `backend/.env`:

```bash
# Optional: Conversation memory window size (default: 10)
CONVERSATION_MEMORY_WINDOW=10
```

## No New Dependencies

All required packages are already installed from previous specs:
- `fastapi>=0.100.0`
- `sqlmodel>=0.0.14`
- `openai>=1.40.0`
- `pyjwt[crypto]>=2.8.0`

## Database Migration

The two new tables (`conversation`, `message`) are created automatically on app startup via `SQLModel.metadata.create_all(engine)` in the existing lifespan handler. No manual migration needed.

## New Files

| File | Description |
|------|-------------|
| `app/models/conversation.py` | Conversation SQLModel table |
| `app/models/message.py` | Message SQLModel table |
| `app/schemas/conversation.py` | Pydantic request/response schemas |
| `app/services/conversation_service.py` | Conversation repository layer |
| `app/services/context_builder.py` | AI context construction with history |
| `app/api/v1/conversations.py` | Route handlers for conversation endpoints |

## Modified Files

| File | Change |
|------|--------|
| `app/core/config.py` | Add `conversation_memory_window: int = 10` |
| `app/models/__init__.py` | Export `Conversation`, `Message` |
| `app/services/ai_service.py` | Add optional `messages` parameter to `interpret_message` |
| `app/main.py` | Register conversations router |

## Testing with curl

### 1. Create a Conversation

```bash
curl -X POST http://localhost:8000/api/v1/conversations \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json"
```

Expected response:
```json
{
  "conversation_id": 1
}
```

### 2. Send a Message

```bash
curl -X POST http://localhost:8000/api/v1/conversations/1/messages \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "Create a task called Buy groceries"}'
```

Expected response:
```json
{
  "reply": "I've created a task called \"Buy groceries\" for you.",
  "action": {
    "type": "create",
    "payload": {
      "title": "Buy groceries",
      "task_id": null,
      "description": null
    }
  }
}
```

### 3. Send a Follow-Up (Context-Aware)

```bash
curl -X POST http://localhost:8000/api/v1/conversations/1/messages \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "Mark it as done"}'
```

Expected response (AI references the task from prior message):
```json
{
  "reply": "Done! I've marked \"Buy groceries\" as complete.",
  "action": {
    "type": "complete",
    "payload": {
      "task_id": "<uuid-of-buy-groceries-task>",
      "title": null,
      "description": null
    }
  }
}
```

### 4. Retrieve Conversation History

```bash
curl -X GET http://localhost:8000/api/v1/conversations/1 \
  -H "Authorization: Bearer $JWT_TOKEN"
```

Expected response:
```json
{
  "conversation_id": 1,
  "messages": [
    {
      "role": "user",
      "content": "Create a task called Buy groceries",
      "created_at": "2026-02-17T10:00:00Z"
    },
    {
      "role": "assistant",
      "content": "I've created a task called \"Buy groceries\" for you.",
      "created_at": "2026-02-17T10:00:01Z"
    },
    {
      "role": "user",
      "content": "Mark it as done",
      "created_at": "2026-02-17T10:01:00Z"
    },
    {
      "role": "assistant",
      "content": "Done! I've marked \"Buy groceries\" as complete.",
      "created_at": "2026-02-17T10:01:01Z"
    }
  ]
}
```

### 5. Cross-User Access (Should Fail)

```bash
curl -X GET http://localhost:8000/api/v1/conversations/1 \
  -H "Authorization: Bearer $OTHER_USER_JWT_TOKEN"
```

Expected response (403):
```json
{
  "detail": "Not authorized to access this conversation."
}
```

## Architecture Verification Checklist

- [ ] New tables created in database (conversation, message)
- [ ] `POST /api/v1/conversations` creates a conversation and returns ID
- [ ] `POST /api/v1/conversations/{id}/messages` persists user message before AI call
- [ ] AI receives conversation history in context (check OpenAI logs)
- [ ] AI response is persisted as assistant message
- [ ] Follow-up messages correctly reference prior context
- [ ] `GET /api/v1/conversations/{id}` returns all messages chronologically
- [ ] Cross-user access returns 403
- [ ] Non-existent conversation returns 404
- [ ] Existing `POST /api/v1/ai/action` still works (backward compatible)
- [ ] Server restart preserves all conversation data
- [ ] Memory window limits context to configured number of messages
