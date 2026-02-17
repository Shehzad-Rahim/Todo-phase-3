# Data Model: AI Conversation Memory

**Feature**: 005-ai-conversation-memory
**Date**: 2026-02-17

## New Database Tables

### Table: `conversation`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | INTEGER | PRIMARY KEY, AUTO INCREMENT | Unique conversation identifier |
| `user_id` | VARCHAR | NOT NULL, INDEX | Owning user's ID (from JWT `sub` claim) |
| `created_at` | TIMESTAMP | NOT NULL, DEFAULT NOW | Conversation creation time |

**Indexes**:
- PRIMARY KEY on `id`
- INDEX on `user_id` (for ownership queries)

**Invariants**:
- Every conversation belongs to exactly one user
- `user_id` matches the JWT `sub` claim format (string)
- Deleting a conversation cascade-deletes all associated messages

### Table: `message`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | INTEGER | PRIMARY KEY, AUTO INCREMENT | Unique message identifier |
| `conversation_id` | INTEGER | NOT NULL, FOREIGN KEY → conversation.id | Parent conversation |
| `role` | VARCHAR | NOT NULL, CHECK IN ('user', 'assistant') | Message author role |
| `content` | TEXT | NOT NULL | Message text content |
| `created_at` | TIMESTAMP | NOT NULL, DEFAULT NOW | Message creation time |

**Indexes**:
- PRIMARY KEY on `id`
- INDEX on `conversation_id` (for message retrieval)
- COMPOSITE INDEX on `(conversation_id, created_at)` (for ordered retrieval with memory window)

**Invariants**:
- Every message belongs to exactly one conversation
- `role` is strictly "user" or "assistant" — no other values allowed
- Messages are ordered chronologically by `created_at` within a conversation
- Referential integrity: message cannot exist without a valid conversation (FK constraint)

## Entity Relationship Diagram

```
┌──────────────┐         ┌──────────────┐         ┌──────────────┐
│     User     │ 1     * │ Conversation │ 1     * │   Message    │
│  (external)  │─────────│              │─────────│              │
│              │         │ id (PK)      │         │ id (PK)      │
│  JWT sub     │         │ user_id (FK) │         │ conv_id (FK) │
│              │         │ created_at   │         │ role         │
│              │         │              │         │ content      │
│              │         │              │         │ created_at   │
└──────────────┘         └──────────────┘         └──────────────┘

                         ┌──────────────┐
                         │    Task      │
                         │  (existing)  │
                         │              │
                         │ id (UUID PK) │
                         │ user_id      │
                         │ title        │
                         │ is_completed │
                         │ created_at   │
                         │ updated_at   │
                         └──────────────┘
```

**Note**: Conversation and Task are independent tables. They share `user_id` for ownership but have no direct foreign key relationship. Tasks are injected into the AI context at request time, not linked to conversations at the data model level.

## SQLModel Definitions

### Conversation Model

```python
class Conversation(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationship: one conversation has many messages
    messages: list["Message"] = Relationship(
        back_populates="conversation",
        sa_relationship_kwargs={"cascade": "all, delete-orphan", "order_by": "Message.created_at"},
    )
```

### Message Model

```python
class Message(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    conversation_id: int = Field(foreign_key="conversation.id", index=True)
    role: str = Field()  # "user" or "assistant"
    content: str = Field()
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationship: message belongs to one conversation
    conversation: Conversation | None = Relationship(back_populates="messages")
```

## Pydantic Schemas (API Layer)

### Request Schemas

```python
class SendMessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=10000)
```

### Response Schemas

```python
class CreateConversationResponse(BaseModel):
    conversation_id: int

class MessageResponse(BaseModel):
    role: str
    content: str
    created_at: datetime

class GetConversationResponse(BaseModel):
    conversation_id: int
    messages: list[MessageResponse]

# Send message response reuses AIActionResponse from schemas/ai.py
# {
#   "reply": "string",
#   "action": { "type": "create"|"update"|"complete"|null, "payload": {...}|null }
# }
```

## Existing Entities (Unchanged)

### Task (Spec 002)

No modifications. Referenced by AI actions within conversations but not linked at the data model level.

- `id`: UUID (primary key)
- `user_id`: string (JWT sub claim)
- `title`: string (max 255 chars)
- `is_completed`: boolean
- `created_at`: datetime
- `updated_at`: datetime

### AIActionResponse (Spec 004)

No modifications. Used as the response schema for the send message endpoint.

- `reply`: string
- `action.type`: "create" | "update" | "complete" | null
- `action.payload`: ActionPayload | null

## New Configuration

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `CONVERSATION_MEMORY_WINDOW` | int | 10 | Maximum number of recent messages included in AI context |

Added to `Settings` class in `core/config.py`:

```python
conversation_memory_window: int = 10
```

## Validation Rules

| Rule | Enforcement Layer | Error Code |
|------|-------------------|------------|
| Conversation must exist | ConversationService | 404 |
| Conversation must belong to authenticated user | ConversationService | 403 |
| Message body must be 1-10,000 characters | Pydantic schema validation | 400 |
| Message role must be "user" or "assistant" | Application code (not user input) | N/A |
| AI response must be valid JSON | AI service layer | 500 |
| Task ID in AI action must exist | AI validator (existing) | 404 |
| Task ID must belong to user | AI validator (existing) | 403 |
| Action type must be supported | AI validator (existing) | 400 |
