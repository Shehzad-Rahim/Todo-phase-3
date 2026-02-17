# Feature Specification: AI Conversation Memory

**Feature Branch**: `005-ai-conversation-memory`
**Created**: 2026-02-17
**Status**: Draft
**Input**: Phase 5 introduces controlled conversational memory for the AI assistant with per-user conversation persistence, context-aware follow-ups, and strict user isolation.

## Problem Statement

In Phase 4, every AI request is stateless — the assistant has no memory of previous interactions. Users must repeat context in every message, making multi-step task management workflows tedious and error-prone. Phase 5 introduces persistent conversation memory so the AI assistant can interpret ambiguous follow-up messages using prior conversation history while preserving strict user isolation and stateless authentication.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start a New Conversation (Priority: P1)

An authenticated user initiates a new conversation with the AI assistant. The system creates a conversation record scoped to that user and returns a conversation identifier.

**Why this priority**: Without the ability to create conversations, no memory-based interaction is possible. This is the foundational capability.

**Independent Test**: Authenticate, send a request to create a conversation, verify a conversation ID is returned and the conversation is persisted in the database under the authenticated user.

**Acceptance Scenarios**:

1. **Given** an authenticated user, **When** they request a new conversation, **Then** a conversation is created in the database with their user ID and a conversation ID is returned.
2. **Given** an authenticated user who already has existing conversations, **When** they request a new conversation, **Then** a new independent conversation is created without affecting existing ones.
3. **Given** a request without a valid JWT, **When** a conversation creation is attempted, **Then** the system returns 401 Unauthorized.

---

### User Story 2 - Send a Message Within a Conversation (Priority: P1)

An authenticated user sends a natural language message within an existing conversation. The system persists the message, constructs context from conversation history, invokes the AI, persists the AI response, and returns the structured reply.

**Why this priority**: Sending messages within conversations is the core interaction. Combined with Story 1, it delivers the minimal viable conversational AI experience.

**Independent Test**: Create a conversation, send a message, verify the user message and assistant reply are both persisted in the database, and verify the structured response matches the expected schema.

**Acceptance Scenarios**:

1. **Given** an authenticated user with an existing conversation, **When** they send a message, **Then** the user message is persisted, the AI processes it with conversation context, the AI reply is persisted, and the structured response is returned.
2. **Given** an authenticated user with an existing conversation, **When** they send "Create a task called Buy groceries", **Then** the response contains a reply confirming the action and an action object with type "create" and appropriate payload.
3. **Given** an authenticated user, **When** they send a message to a conversation they do not own, **Then** the system returns 403 Forbidden.
4. **Given** an authenticated user, **When** they send a message to a conversation ID that does not exist, **Then** the system returns 404 Not Found.

---

### User Story 3 - Context-Aware Follow-Up Messages (Priority: P1)

An authenticated user sends a follow-up message that references previous messages in the conversation. The AI uses conversation history to correctly interpret the ambiguous follow-up.

**Why this priority**: Context-aware follow-ups are the primary reason for introducing conversation memory. Without this, the feature provides no value over Phase 4's stateless endpoint.

**Independent Test**: Create a conversation, send "Create a task called Prepare presentation", then follow up with "Mark it as done". Verify the AI correctly identifies the previously created task and produces a complete action for it.

**Acceptance Scenarios**:

1. **Given** an authenticated user who previously said "Create a task called Prepare presentation" in the conversation, **When** they follow up with "Mark it as done", **Then** the AI uses conversation history to identify the correct task and produces a complete action.
2. **Given** an authenticated user who previously discussed multiple tasks, **When** they say "Update the first one", **Then** the AI uses conversation context to resolve "the first one" to the correct task.
3. **Given** an authenticated user sending a first message in a new conversation, **When** they say "Mark it as done" with no prior context, **Then** the AI asks for clarification rather than hallucinating a task reference.

---

### User Story 4 - Retrieve Conversation History (Priority: P2)

An authenticated user retrieves the full message history of one of their conversations. The system returns all messages in chronological order.

**Why this priority**: Retrieving history enables the frontend to display prior conversations. This is secondary to the core send/receive flow but essential for a complete user experience.

**Independent Test**: Create a conversation, send multiple messages, then retrieve the conversation. Verify all messages are returned in chronological order with correct roles and content.

**Acceptance Scenarios**:

1. **Given** an authenticated user with a conversation containing messages, **When** they retrieve the conversation, **Then** all messages are returned in chronological order with role, content, and timestamp.
2. **Given** an authenticated user, **When** they attempt to retrieve a conversation they do not own, **Then** the system returns 403 Forbidden.
3. **Given** an authenticated user, **When** they attempt to retrieve a conversation that does not exist, **Then** the system returns 404 Not Found.
4. **Given** an authenticated user with a new empty conversation, **When** they retrieve it, **Then** an empty messages array is returned.

---

### User Story 5 - User Isolation of Conversations (Priority: P1)

The system enforces that no user can access, view, or send messages to another user's conversations. Isolation is enforced at the database query level and verified at the authorization layer.

**Why this priority**: Security is non-negotiable. User isolation must be absolute per the constitution. A breach here compromises all conversation data.

**Independent Test**: Create conversations for two different users. Attempt cross-user access on all endpoints (create message, retrieve conversation). Verify all attempts are rejected with 403.

**Acceptance Scenarios**:

1. **Given** User A owns conversation C1, **When** User B attempts to send a message to C1, **Then** the system returns 403 Forbidden and no message is persisted.
2. **Given** User A owns conversation C1, **When** User B attempts to retrieve C1, **Then** the system returns 403 Forbidden and no data is returned.
3. **Given** User A, **When** they list or access conversations, **Then** only their own conversations are visible; no other user's conversations appear in any query result.

---

### Edge Cases

- What happens when a conversation has more messages than the memory window (default 10)? Only the most recent N messages are included in the AI context; older messages remain persisted but are not sent to the AI.
- What happens when the AI produces invalid JSON in a conversation context? The system returns a safe error, persists the user message but does not persist a malformed assistant response.
- What happens when the AI hallucinates a task ID in a follow-up? The validation layer catches it identically to Phase 4 — the task ID is verified against the database and user ownership before execution.
- What happens when a JWT expires between creating a conversation and sending a message? The JWT is validated on every request independently; an expired token on the second request returns 401 regardless of prior valid interactions.
- What happens when a user sends an empty message? The system returns 400 Bad Request; no message is persisted.
- What happens when a user sends a message exceeding 10,000 characters? The system returns 400 Bad Request before AI processing begins.
- What happens when the OpenAI service is unavailable during a conversation? The user message is persisted, but no assistant message is stored. The system returns 503 Service Unavailable.
- What happens when a conversation is deleted? All associated messages are cascade-deleted. The conversation ID becomes invalid for all subsequent operations.

## Requirements *(mandatory)*

### Functional Requirements

**Conversation Management**
- **FR-001**: System MUST expose a `POST /api/v1/conversations` endpoint that creates a new conversation scoped to the authenticated user and returns the conversation ID.
- **FR-002**: System MUST expose a `GET /api/v1/conversations/{conversation_id}` endpoint that returns the conversation's message history in chronological order.
- **FR-003**: System MUST expose a `POST /api/v1/conversations/{conversation_id}/messages` endpoint that accepts a user message, processes it with AI using conversation context, and returns a structured response.
- **FR-004**: All conversation endpoints MUST require a valid JWT in the `Authorization: Bearer <token>` header.

**Message Persistence**
- **FR-005**: Every user message sent to a conversation MUST be persisted in the database before AI processing begins.
- **FR-006**: Every valid AI response MUST be persisted as an assistant message in the database after successful processing.
- **FR-007**: If AI processing fails, the user message MUST still be persisted but no assistant message is stored.
- **FR-008**: Messages MUST be stored with role ("user" or "assistant"), content (text), and creation timestamp.

**Context Construction**
- **FR-009**: When processing a message, the system MUST fetch the most recent N messages from the conversation (configurable, default 10).
- **FR-010**: The AI context MUST include: (1) system prompt, (2) user's current tasks, (3) recent conversation messages in chronological order.
- **FR-011**: The context construction MUST be deterministic — the same conversation state MUST produce the same prompt structure.
- **FR-012**: The memory window size MUST be configurable via environment variable with a default of 10 messages.

**AI Output Contract**
- **FR-013**: The AI MUST continue to produce structured output conforming to the Phase 4 schema:
  ```
  {
    "reply": "string",
    "action": {
      "type": "create" | "update" | "complete" | null,
      "payload": { ... } | null
    }
  }
  ```
- **FR-014**: All Phase 4 validation rules (FR-011 through FR-018 of Spec 004) remain in effect for conversation-based messages.
- **FR-015**: Message body MUST be limited to 10,000 characters maximum (consistent with Spec 004 FR-018).

**Authorization & Isolation**
- **FR-016**: Conversation ownership MUST be verified on every request by checking `conversation.user_id == JWT user_id`.
- **FR-017**: Users MUST NOT be able to access, send messages to, or retrieve conversations belonging to other users.
- **FR-018**: All database queries for conversations and messages MUST be scoped by authenticated user ID.
- **FR-019**: Cross-user conversation access attempts MUST return 403 Forbidden.

**Data Integrity**
- **FR-020**: Deleting a conversation MUST cascade-delete all associated messages.
- **FR-021**: Messages MUST maintain referential integrity — a message cannot exist without a valid conversation.
- **FR-022**: Conversation reconstruction from the database MUST produce the same state regardless of which server instance handles the request.

**Architecture Separation**
- **FR-023**: Conversation persistence logic MUST reside in a dedicated repository layer, separate from route handlers.
- **FR-024**: AI context construction logic MUST reside in a dedicated context builder, separate from the AI service layer.
- **FR-025**: Route handlers MUST only orchestrate the pipeline: authenticate, validate conversation ownership, build context, call AI service, validate response, execute action, persist messages, respond.
- **FR-026**: The existing AI service, validation, and action executor layers from Phase 4 MUST be reused without duplication.

**Error Responses**
- **FR-027**: Missing or invalid JWT MUST return 401 Unauthorized.
- **FR-028**: Conversation ownership mismatch MUST return 403 Forbidden.
- **FR-029**: Non-existent conversation ID MUST return 404 Not Found.
- **FR-030**: Invalid AI JSON response MUST return 500 with a safe, user-friendly message.
- **FR-031**: Unsupported action types MUST return 400 Bad Request.
- **FR-032**: Empty or missing message body MUST return 400 Bad Request.
- **FR-033**: Message exceeding 10,000 characters MUST return 400 Bad Request.
- **FR-034**: AI service unavailability MUST return 503 Service Unavailable.
- **FR-035**: All error responses MUST be structured JSON with consistent format (no stack traces).

### Key Entities

- **Conversation**: A container for a sequence of messages between one user and the AI assistant. Attributes: unique identifier, owning user reference, creation timestamp. A conversation belongs to exactly one user and contains zero or more messages.
- **Message**: A single exchange unit within a conversation. Attributes: unique identifier, parent conversation reference, role (user or assistant), text content, creation timestamp. Messages are always ordered chronologically within a conversation.
- **Task** (existing from Spec 002): Referenced by AI actions. No changes to the task model.
- **AI Action Response** (existing from Spec 004): The structured reply format. No changes to the schema.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can send follow-up messages that reference prior conversation context, and the AI correctly resolves references at least 85% of the time for common follow-up patterns (e.g., "mark it as done", "rename that one", "what about the other task").
- **SC-002**: 100% of cross-user conversation access attempts are blocked; no user can read, write, or interact with another user's conversations.
- **SC-003**: Conversation history survives server restarts with zero data loss — all persisted messages are retrievable after restart.
- **SC-004**: The system processes conversational messages within the same performance envelope as Phase 4 single-request messages (no more than 2x latency increase from context retrieval).
- **SC-005**: 100% of AI responses within conversations are validated identically to Phase 4; no malformed or unauthorized actions reach the database.
- **SC-006**: Users can create conversations and retrieve full message history with all messages in correct chronological order.
- **SC-007**: The memory window correctly limits context to the configured number of recent messages, preventing token overflow regardless of conversation length.

## Scope

### In Scope

- Conversation database model with user ownership
- Message database model with role, content, and timestamps
- `POST /api/v1/conversations` — create a new conversation
- `GET /api/v1/conversations/{conversation_id}` — retrieve conversation with message history
- `POST /api/v1/conversations/{conversation_id}/messages` — send a message and receive AI response
- Conversation repository layer for persistence operations
- AI context builder for constructing prompts with conversation history
- Configurable memory window (default 10 messages)
- Conversation ownership validation on all endpoints
- Cascade deletion of messages when conversation is deleted
- Reuse of existing Phase 4 AI service, validation, and action executor layers

### Out of Scope

- Cross-user shared conversations or collaborative messaging
- Long-term semantic memory indexing or summarization
- Vector databases or embedding-based retrieval
- Real-time streaming or WebSocket-based message delivery
- Background summarization jobs or automatic context compression
- Autonomous AI task execution (AI only acts in response to user messages)
- Conversation listing endpoint (retrieving all user conversations)
- Conversation deletion endpoint (may be added in a future spec)
- Conversation title or metadata (conversations are identified by ID only)
- Frontend UI changes (covered by a separate spec)
- Delete task via AI (consistent with Spec 004 scope)

## Assumptions

- Authentication system from Spec 001 is fully implemented and operational.
- Task CRUD API from Spec 002 is fully implemented and operational.
- AI task actions from Spec 004 are fully implemented and operational.
- `user_id` is a string matching the JWT `sub` claim format (consistent with Specs 001/002/004).
- The OpenAI API is the AI provider; API key is stored as an environment variable.
- The user's task list is small enough to inject into the AI context alongside conversation history (reasonable for a personal todo app).
- The memory window default of 10 messages (5 user + 5 assistant turns) provides sufficient context for common follow-up patterns without exceeding token limits.
- SQLModel is used for all database models (consistent with constitution VIII).

## Dependencies

- **Spec 001** (Cross-Service Authentication): JWT validation, `get_current_user_id` utility.
- **Spec 002** (Task CRUD API): Task model, database operations for create/update/complete.
- **Spec 004** (AI Task Actions): AI service layer, validation layer, action executor layer, structured output schema.
- **OpenAI API**: External AI service for natural language interpretation.
- **Environment variable** `OPENAI_API_KEY` must be configured.
- **Environment variable** `CONVERSATION_MEMORY_WINDOW` (optional, default 10) for configuring context window size.
