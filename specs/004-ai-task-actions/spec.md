# Feature Specification: AI-Powered Task Actions

**Feature Branch**: `004-ai-task-actions`
**Created**: 2026-02-16
**Status**: Draft
**Input**: Phase 4 upgrades the AI assistant from advisory-only chat to a structured task-action assistant capable of interpreting natural language, producing structured JSON output, and triggering validated backend task operations.

## Problem Statement

Users currently manage tasks through direct API calls or UI forms. Phase 4 introduces a natural language interface where users can create, update, and complete tasks by describing their intent in plain language. The AI interprets the intent, produces a structured action, and the backend validates and executes it. The AI is never trusted without backend validation; the database remains the sole source of truth.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create Task via Natural Language (Priority: P1)

An authenticated user types a natural language message describing a task they want to create. The system interprets the message, creates the task, and confirms the action.

**Why this priority**: Task creation via natural language is the foundational AI-assisted capability. Without it, the AI assistant provides no actionable value beyond conversation.

**Independent Test**: Authenticate, send a natural language message like "Create a task to finish the report tomorrow", verify a task is created in the database with the correct title and user ownership, and verify a confirmation reply is returned.

**Acceptance Scenarios**:

1. **Given** an authenticated user, **When** they send "Create a task to finish the report tomorrow", **Then** a new task is created with title derived from the message, owned by the authenticated user, and a confirmation reply is returned.
2. **Given** an authenticated user, **When** they send "Add a task called Buy groceries", **Then** a task titled "Buy groceries" is created under their user ID.
3. **Given** an authenticated user, **When** they send "I need to prepare the presentation for Monday", **Then** the AI interprets the create intent and creates a task with an appropriate title.
4. **Given** an authenticated user, **When** they send "Create a task" with no identifiable title, **Then** the AI reply asks for clarification and no task is created (action type is null).

---

### User Story 2 - Complete Task via Natural Language (Priority: P1)

An authenticated user tells the assistant to mark a task as complete. The system identifies the task, validates ownership, marks it complete, and confirms.

**Why this priority**: Completing tasks is equally critical to creating them. Together they form the minimal viable AI-assisted workflow.

**Independent Test**: Authenticate, create a task, then send "Mark task 3 as done", verify the task's completion status changes in the database and a confirmation reply is returned.

**Acceptance Scenarios**:

1. **Given** an authenticated user who owns task with ID X, **When** they send "Mark task X as done", **Then** the task is marked complete and a confirmation reply is returned.
2. **Given** an authenticated user, **When** they send "Complete task X" where X belongs to another user, **Then** the action is rejected, no database change occurs, and an error reply is returned.
3. **Given** an authenticated user, **When** they send "Mark task 999 as done" where task 999 does not exist, **Then** the action is rejected with an appropriate error reply.
4. **Given** an authenticated user, **When** they send "I finished my report task", **Then** the AI interprets the complete intent and identifies the correct task from the user's task list context.

---

### User Story 3 - Update Task via Natural Language (Priority: P2)

An authenticated user asks the assistant to rename or update a task. The system identifies the task, validates ownership, applies the update, and confirms.

**Why this priority**: Updating tasks is important but secondary to creation and completion. Users can still manually update tasks via existing CRUD endpoints.

**Independent Test**: Authenticate, create a task, then send "Rename task 3 to Submit invoice", verify the task title is updated in the database and a confirmation reply is returned.

**Acceptance Scenarios**:

1. **Given** an authenticated user who owns task with ID X, **When** they send "Rename task X to Submit invoice", **Then** the task title is updated to "Submit invoice" and a confirmation reply is returned.
2. **Given** an authenticated user who owns task with ID X, **When** they send "Change the description of task X to Need to submit by Friday", **Then** the task description is updated and a confirmation is returned.
3. **Given** an authenticated user, **When** they send "Update task X" where X belongs to another user, **Then** the action is rejected with no database change.
4. **Given** an authenticated user, **When** they send "Update task 999" where task 999 does not exist, **Then** the action is rejected with an appropriate error reply.

---

### User Story 4 - Conversational Response Without Action (Priority: P2)

A user sends a message that does not require any task operation. The AI provides a helpful conversational response without triggering any database action.

**Why this priority**: The AI must gracefully handle non-actionable messages to avoid accidental task mutations and provide a natural user experience.

**Independent Test**: Send "What's the weather today?" or "Hello", verify no database changes occur and a conversational reply is returned with action type null.

**Acceptance Scenarios**:

1. **Given** an authenticated user, **When** they send "Hello, how are you?", **Then** the system returns a conversational reply with action type null and payload null.
2. **Given** an authenticated user, **When** they send "What tasks do I have?", **Then** the system returns a conversational reply summarizing their tasks (from injected context) with no mutation action.
3. **Given** an authenticated user, **When** they send an ambiguous message like "task 5", **Then** the AI asks for clarification rather than guessing an action.

---

### User Story 5 - Validation Rejects Invalid AI Output (Priority: P1)

The backend validation layer catches and safely handles malformed or invalid AI responses, ensuring database integrity is never compromised.

**Why this priority**: This is a security-critical story. The AI is an untrusted component; the validation layer is the last line of defense before database mutation.

**Independent Test**: Simulate an AI response with malformed JSON, a hallucinated task ID, or an unsupported action type, verify the system returns a safe error and no database changes occur.

**Acceptance Scenarios**:

1. **Given** the AI produces malformed JSON, **When** the validation layer processes it, **Then** a safe error response is returned to the user and no database changes occur.
2. **Given** the AI produces a task ID that does not exist, **When** the validation layer checks ownership, **Then** the action is rejected with an appropriate error.
3. **Given** the AI produces a task ID owned by another user, **When** the validation layer checks ownership, **Then** the action is rejected with 403 Forbidden.
4. **Given** the AI produces an unsupported action type, **When** the validation layer processes it, **Then** the action is rejected with a 400 error.

---

### Edge Cases

- What happens when the AI returns valid JSON but with missing required fields? The validation layer MUST reject the action and return a structured error.
- What happens when the user sends an extremely long message (>10,000 characters)? The system MUST reject with 400 Bad Request before AI processing.
- What happens when the AI service (OpenAI) is unavailable? The system MUST return 503 Service Unavailable with a user-friendly message.
- What happens when the user references a task by title instead of ID? The AI MUST only reference tasks by ID from the injected context; ambiguous title references MUST trigger clarification.
- What happens when the JWT expires during AI processing? The JWT MUST be validated before AI processing begins; mid-request expiration does not affect an already-validated request.
- What happens when the AI suggests creating a task with a title exceeding 255 characters? The validation layer MUST enforce the title length limit from Spec 002.

## Requirements *(mandatory)*

### Functional Requirements

**Endpoint**
- **FR-001**: System MUST expose a `POST /api/v1/ai/action` endpoint that accepts a natural language message and returns a structured response with an optional task action.
- **FR-002**: The endpoint MUST require a valid JWT in the `Authorization: Bearer <token>` header.
- **FR-003**: The request body MUST contain a `message` field of type string.
- **FR-004**: The response MUST contain a `reply` field (string) and an `action` object.

**AI Output Contract**
- **FR-005**: The AI MUST produce structured output conforming to this schema:
  ```
  {
    "reply": "natural language response string",
    "action": {
      "type": "create" | "update" | "complete" | null,
      "payload": { ... } | null
    }
  }
  ```
- **FR-006**: When no task operation is required, `action.type` MUST be null and `action.payload` MUST be null.
- **FR-007**: For `create` actions, payload MUST contain `title` (string, required) and MAY contain `description` (string, optional).
- **FR-008**: For `update` actions, payload MUST contain `task_id` (string, UUID format) and at least one of `title` (string) or `description` (string).
- **FR-009**: For `complete` actions, payload MUST contain `task_id` (string, UUID format).
- **FR-010**: The AI MUST NOT produce action types other than `create`, `update`, `complete`, or `null`.

**Validation Rules**
- **FR-011**: JWT MUST be validated before any AI processing occurs.
- **FR-012**: AI output MUST be parsed strictly as JSON; invalid JSON MUST result in a safe error response.
- **FR-013**: All `task_id` values MUST be verified to exist in the database.
- **FR-014**: All `task_id` values MUST be verified to belong to the authenticated user.
- **FR-015**: Cross-user task references MUST be rejected with 403 Forbidden.
- **FR-016**: Database operations MUST NOT rely solely on AI claims; all values MUST be independently validated.
- **FR-017**: Task titles from AI output MUST be validated against the 255-character limit (per Spec 002 FR-006).
- **FR-018**: Message body MUST be limited to 10,000 characters maximum.

**AI System Prompt**
- **FR-019**: The system prompt MUST define the assistant's role as a task management helper.
- **FR-020**: The system prompt MUST instruct the AI to respond ONLY in the defined JSON schema.
- **FR-021**: The system prompt MUST forbid the AI from hallucinating task IDs.
- **FR-022**: The system prompt MUST restrict actions to the supported schema (create, update, complete, null).
- **FR-023**: The user's current tasks MUST be injected into the system prompt as context so the AI can reference real task IDs.
- **FR-024**: The system prompt MUST forbid the AI from referencing tasks not present in the injected context.

**Architecture Separation**
- **FR-025**: AI interpretation logic MUST reside in a dedicated service layer, separate from route handlers.
- **FR-026**: Validation logic MUST reside in a dedicated validation layer, separate from both AI service and route handlers.
- **FR-027**: Database action execution MUST reside in a dedicated executor layer.
- **FR-028**: Route handlers MUST only orchestrate the pipeline: authenticate, call AI service, validate, execute, respond.

**Error Responses**
- **FR-029**: Missing or invalid JWT MUST return 401 Unauthorized.
- **FR-030**: Invalid JSON from AI MUST return a safe error with status 500 and a user-friendly message (no stack traces).
- **FR-031**: Non-existent task IDs MUST return 404 Not Found.
- **FR-032**: Cross-user task access MUST return 403 Forbidden.
- **FR-033**: Unsupported action types MUST return 400 Bad Request.
- **FR-034**: AI service unavailability MUST return 503 Service Unavailable.
- **FR-035**: All error responses MUST be structured JSON with consistent format.

### Non-Functional Requirements

- **NFR-001**: The endpoint MUST remain stateless; no session or conversation state stored in memory.
- **NFR-002**: AI processing MUST complete within a reasonable time; requests exceeding 30 seconds MUST timeout gracefully.
- **NFR-003**: The system MUST NOT expose AI API keys or internal configuration in error responses.
- **NFR-004**: All database operations MUST be scoped by authenticated user ID.

### Key Entities

- **AI Action Request**: A user's natural language message submitted to the AI endpoint. Attributes: `message` (string).
- **AI Action Response**: The system's structured reply. Attributes: `reply` (string), `action` (object containing `type` and `payload`).
- **Task** (existing from Spec 002): A todo item belonging to a user. Attributes: `id` (UUID), `user_id` (string), `title` (string, max 255 chars), `is_completed` (boolean), `created_at` (datetime), `updated_at` (datetime).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can create tasks by describing them in natural language with at least 90% intent recognition accuracy for common phrasing patterns.
- **SC-002**: Users can mark tasks complete via natural language with correct task identification.
- **SC-003**: Users can update task titles via natural language with correct task identification.
- **SC-004**: 100% of cross-user task action attempts are blocked; no user can modify another user's tasks through the AI endpoint.
- **SC-005**: 100% of malformed AI outputs are caught by the validation layer; no invalid data reaches the database.
- **SC-006**: Non-actionable messages return conversational replies without any database mutations.
- **SC-007**: The system fails safely in all error scenarios; database integrity is preserved under all conditions.

## Scope

### In Scope

- `POST /api/v1/ai/action` endpoint with JWT authentication
- AI service layer for system prompt construction and AI API invocation
- Structured JSON output schema for AI responses
- Validation layer for schema validation, ownership verification, and action authorization
- Action executor layer for database operations (create, update, complete)
- Task context injection into AI system prompt
- Error handling for all failure modes (malformed AI output, invalid task IDs, cross-user access, AI service unavailability)

### Out of Scope

- Multi-user collaboration or shared task access
- Bulk operations (multiple tasks in one message)
- Background automation or scheduled AI actions
- Autonomous AI behavior (AI never acts without user message)
- Memory persistence across sessions (each request is independent)
- Real-time streaming of AI responses
- Delete task via AI (only create, update, complete supported)
- Conversation history persistence (each AI request is stateless)
- Frontend UI changes (covered by separate spec)
- List/read task operations via AI (tasks are provided as context; listing is not a mutation)

## Assumptions

- Authentication system from Spec 001 is fully implemented and operational.
- Task CRUD API from Spec 002 is fully implemented and operational.
- `user_id` is a string matching the JWT `sub` claim format (consistent with Spec 001/002).
- Task IDs are UUIDs (consistent with Spec 002 FR-001).
- The OpenAI API is the AI provider; API key is stored as an environment variable.
- The user's task list is small enough to inject into a single system prompt (reasonable for a personal todo app).
- Title validation follows the same 255-character limit established in Spec 002.

## Dependencies

- Spec 001 (Cross-Service Authentication): JWT validation, `get_current_user_id` utility.
- Spec 002 (Task CRUD API): Task model, database operations for create/update/complete.
- OpenAI API: External AI service for natural language interpretation.
- Environment variable `OPENAI_API_KEY` must be configured.
