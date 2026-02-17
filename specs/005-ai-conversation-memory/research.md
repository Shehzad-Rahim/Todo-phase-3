# Research: AI Conversation Memory

**Feature**: 005-ai-conversation-memory
**Date**: 2026-02-17

## RQ-1: How to model conversations and messages in SQLModel?

**Decision**: Two separate SQLModel tables with a one-to-many relationship. `Conversation` has an auto-incrementing integer PK and `user_id` FK. `Message` has an auto-incrementing integer PK, `conversation_id` FK, `role` (string enum), and `content` (text).

**Rationale**: SQLModel supports SQLAlchemy relationships natively. Auto-incrementing integers are simpler than UUIDs for internal-only entities that don't need to be referenced across systems. The spec explicitly requires `conversation_id: number` in the API response, confirming integer type. Cascade deletion is handled via SQLAlchemy's `cascade="all, delete-orphan"` on the relationship, ensuring `FR-020` compliance.

**Alternatives considered**:
- UUID primary keys (used for Task model): Rejected because conversations are not cross-system identifiers. Tasks use UUIDs because they're referenced in AI payloads and need collision resistance. Conversations are backend-internal with sequential access patterns.
- Single table with JSON array for messages: Rejected — violates relational integrity, makes querying individual messages impossible, prevents efficient memory window queries.
- MongoDB/NoSQL document store: Out of scope per constitution (Neon PostgreSQL only).

## RQ-2: How to modify `interpret_message` for multi-turn context?

**Decision**: Add an optional `messages` parameter to `interpret_message`. When provided, it replaces the internally-constructed `[system, user]` message array with the pre-built conversation context. When `None` (default), the function behaves identically to Phase 4 — fully backward compatible.

**Rationale**: Minimal change principle. The existing Phase 4 `POST /api/v1/ai/action` endpoint continues to work unchanged. The new conversation endpoint uses the `messages` parameter to pass the full context built by `context_builder.py`. This satisfies FR-026 (reuse without duplication).

**Alternatives considered**:
- Create a separate `interpret_conversation_message` function: Rejected — duplicates the OpenAI call logic, violates FR-026.
- Refactor `interpret_message` to always require messages: Rejected — would break the Phase 4 endpoint or require modifying it, which is unnecessary change.
- Pass conversation ID to `interpret_message` and let it fetch history: Rejected — violates separation of concerns. The AI service should not know about conversation storage.

## RQ-3: How to construct the context builder's message array?

**Decision**: The context builder assembles an OpenAI-compatible messages array:
1. System message: `build_system_prompt(user_tasks)` — reuses existing function
2. Conversation history: Last N messages from DB, mapped to `{"role": "user"|"assistant", "content": "..."}`
3. Current user message: Appended as the final user message

The memory window (N) is configurable via `CONVERSATION_MEMORY_WINDOW` env var, default 10.

**Rationale**: This structure follows the OpenAI Chat Completions API format. The system prompt always comes first, followed by conversation turns, ending with the new user message. This produces deterministic context for the same conversation state (FR-011). The memory window prevents token overflow by limiting the number of historical messages.

**Alternatives considered**:
- Include all messages (no window): Rejected — unbounded token growth would eventually exceed model context limits and increase costs.
- Summarize older messages: Out of scope per spec (no background summarization).
- Use token counting instead of message counting: More precise but adds complexity. Message counting is simpler and predictable; 10 messages at ~100 tokens each = ~1000 tokens of history, well within limits for a personal todo app.

## RQ-4: How to handle conversation ownership verification?

**Decision**: Two-step verification pattern:
1. First, query conversation by ID only to check existence → 404 if not found
2. Then, check `conversation.user_id == jwt_user_id` → 403 if mismatch

This is implemented in `ConversationService.get_conversation(conversation_id, user_id)` which raises appropriate HTTPExceptions.

**Rationale**: Disambiguating 404 (not found) from 403 (forbidden) provides clearer error semantics. A single query `WHERE id=? AND user_id=?` returning no rows is ambiguous — the conversation might not exist, or the user might not own it. The two-step approach matches the error handling spec (FR-028 = 403, FR-029 = 404).

**Alternatives considered**:
- Single query with combined WHERE clause: Simpler but loses error specificity. Would have to return 404 for both cases, which masks authorization failures.
- Query by ID first, then check ownership in application code: This is essentially what we're doing, but encapsulated in the service layer.

**Security note**: This approach does reveal conversation existence to unauthorized users (403 vs 404). For a personal todo app, this is acceptable. For multi-tenant systems, 404 for both cases would be preferred to prevent enumeration. This could be changed in a future spec if needed.

## RQ-5: When to persist user messages relative to AI processing?

**Decision**: Persist the user message **before** calling the AI service. Persist the assistant message **after** successful AI processing only.

**Rationale**: FR-005 requires user messages to be persisted before AI processing. FR-007 requires that failed AI calls still preserve the user message. Persisting first ensures no user input is lost, even during AI outages. If AI fails, the conversation shows the user's message without a response — the user can retry. The assistant message is only persisted for valid AI responses (FR-006); malformed AI output is not stored.

**Alternatives considered**:
- Persist both in a transaction after AI success: Rejected — loses user message on AI failure, violating FR-007.
- Persist both before AI processing (with placeholder assistant message): Rejected — creates invalid/incomplete records that need cleanup.
- Persist user message, call AI, then persist both in a transaction: Unnecessary complexity — the user message is already committed, and the assistant message is a simple insert.

## RQ-6: Should the existing `POST /api/v1/ai/action` endpoint be modified?

**Decision**: No. The Phase 4 stateless endpoint remains unchanged. The new conversation endpoints are additive.

**Rationale**: The spec explicitly states Phase 4 functionality is preserved. The stateless endpoint serves a valid use case (single-shot AI actions without conversation context). Keeping it ensures backward compatibility and follows the "smallest viable change" principle.

**Alternatives considered**:
- Deprecate `/api/v1/ai/action` in favor of conversation-only flow: Rejected — spec says Phase 4 stays. Single-shot actions are still useful.
- Route both through conversation (auto-create ephemeral conversations): Over-engineering — adds DB overhead for simple single-shot requests.

## RQ-7: What happens to the system prompt in multi-turn context?

**Decision**: The system prompt is included as the first message in every AI call, exactly as in Phase 4. The `build_system_prompt` function is reused without modification. User tasks are re-fetched on every request to ensure the context reflects current task state.

**Rationale**: The system prompt defines the AI's behavior rules and injects current task context. Re-fetching tasks on each message ensures the AI always sees the latest task list, including tasks created/updated earlier in the same conversation. This is critical for follow-up accuracy — if the user says "Create a task called X" and then "Mark it as done", the second call must see the newly created task in its context.

**Alternatives considered**:
- Cache task context per conversation: Rejected — would show stale task state, violating determinism and potentially causing hallucinated task references.
- Include task context only in the first message: Rejected — OpenAI processes the full message array on each call; stale task lists in earlier messages could confuse the model.
