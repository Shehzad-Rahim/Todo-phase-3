<!--
SYNC IMPACT REPORT
==================
Version change: 1.0.0 → 2.0.0 (MAJOR - backward-incompatible restructuring)
Bump rationale: Complete restructuring from 5 principles to 15 principles,
  scope expansion from Phase I to Phase II + Phase III, new architectural
  layers (Agent, MCP, Conversation Engine) introduced, existing principles
  redefined with expanded enforcement rules.

Modified principles:
  - "I. User Isolation" → absorbed into "VIII. Database Integrity Rules"
    (user_id ownership enforcement retained)
  - "II. Stateless Authentication" → split into "II. Stateless Server
    Principle" (broader scope) + "III. Authentication Model" (refined)
  - "III. Single Source of Truth for Identity" → absorbed into
    "III. Authentication Model" (JWT-only identity)
  - "IV. API Contract Stability" → replaced by "VII. Spec Separation Rules"
    (architectural boundary enforcement)
  - "V. Spec-First Development" → expanded as "XI. Development Workflow"
    (mandatory Agentic Dev Stack)

Added sections:
  - I. Layered Architecture (Strict Boundaries)
  - IV. MCP Tool Contract Rules
  - V. Agent Behavior Rules
  - VI. Conversation Engine Rules
  - X. Natural Language Command Interpretation
  - XII. Prohibited Practices
  - XIII. Scalability Guarantees
  - XIV. Determinism Requirement
  - XV. Deliverable Structure

Removed sections:
  - "Explicit Non-Goals" (moved to per-spec scope; no longer constitutional)
  - "Success Criteria (Project-Level)" (moved to per-spec acceptance criteria)
  - "Constitution Stability Rule" (absorbed into Governance amendment process)

Templates requiring updates:
  ✅ plan-template.md - Constitution Check section is generic; aligns with
     new principles (gates determined by constitution file at runtime)
  ✅ spec-template.md - Requirements and Success Criteria sections are
     generic templates; compatible with expanded principles
  ✅ tasks-template.md - Phase structure supports user story isolation;
     compatible with new layered architecture principles

Follow-up TODOs: None
-->

# Todo AI System Constitution

**Phase**: II + III | **Governs**: All specs in this repository

## Core Principles

### I. Layered Architecture (Strict Boundaries)

The system MUST follow this layered architecture:

```
Frontend (ChatKit UI)
    ↓
Chat API (FastAPI)
    ↓
Agent Layer (OpenAI Agents SDK)
    ↓
MCP Server (Official MCP SDK)
    ↓
Database (Neon PostgreSQL via SQLModel)
```

**Rationale**: Strict layering enforces separation of concerns,
prevents coupling, and enables independent development and testing
of each layer.

**Enforcement**:
- Each layer MUST have a single responsibility
- No layer MUST bypass lower layers
- No layer MUST merge responsibilities across specs
- No layer may directly access a non-adjacent layer

### II. Stateless Server Principle

The FastAPI server MUST remain stateless.

**Rationale**: Stateless design enables horizontal scaling, survives
container restarts, and eliminates session storage dependencies.

**Enforcement**:
- No in-memory session storage
- No global conversation variables
- No in-process caching of conversation state
- No reliance on runtime memory between requests
- All persistent state MUST be stored in the database:
  Tasks, Conversations, Messages
- The server MUST be restart-safe

### III. Authentication Model

Authentication MUST follow a dual-layer approach: Better Auth for
frontend session management, JWT for backend API protection.

**Rationale**: Separating frontend sessions from backend tokens
enables independent scaling and eliminates cookie-based CORS
complexity.

**Enforcement**:
- Better Auth MUST manage frontend sessions
- JWT (HS256) MUST be used for backend API authentication
- Authorization header MUST use Bearer tokens
- No cookie-based backend authentication
- No credential-based CORS dependencies
- Backend MUST validate JWT on every protected endpoint
- User identity MUST be derived only from the verified JWT payload

### IV. MCP Tool Contract Rules

All MCP tools MUST be stateless, explicit, and database-direct.

**Rationale**: Stateless tools with explicit parameters ensure
deterministic behavior, testability, and prevent hidden state
from leaking between requests.

**Enforcement**:
- All MCP tools MUST:
  - Be stateless
  - Accept explicit `user_id`
  - Perform database operations directly
  - Return structured JSON responses
  - Handle errors gracefully
  - Never mutate state outside database
- Tools MUST NOT:
  - Store state in memory
  - Call the Agent layer
  - Access HTTP context
- Tool outputs MUST match declared schema exactly

### V. Agent Behavior Rules

The Agent Layer MUST use OpenAI Agents SDK exclusively and
delegate all data operations to MCP tools.

**Rationale**: Constraining the agent to tool-mediated operations
ensures traceability, prevents unauthorized data access, and
maintains the layered architecture.

**Enforcement**:
- MUST use OpenAI Agents SDK only
- MUST use MCP tools exclusively for task operations
- MUST NOT perform direct DB writes
- MUST NOT embed business logic inside prompts
- Agent behavior MUST follow deterministic mapping:
  `User Intent → Tool Selection → Tool Execution → Confirmation`
- Agent MUST confirm successful operations
- Agent MUST gracefully handle tool errors
- Agent MUST NOT hallucinate task IDs
- Agent MUST always rely on tool output as source of truth

### VI. Conversation Engine Rules

The Chat API MUST reconstruct conversation state from the database
on every request.

**Rationale**: Database-backed conversation reconstruction ensures
deterministic replay, survives restarts, and prevents state drift.

**Enforcement**:
- On every request, the Chat API MUST:
  1. Fetch conversation history from database
  2. Append new user message
  3. Persist user message
  4. Run agent with MCP tools
  5. Persist assistant response
  6. Return response
  7. Hold no runtime state
- Conversation reconstruction MUST be deterministic

### VII. Spec Separation Rules

Each spec MUST define exactly one architectural boundary.

**Rationale**: Single-boundary specs prevent coupling between layers
and enable independent implementation, testing, and review.

**Enforcement**:
- Spec boundaries:
  - Spec 4: MCP Server & Tools
  - Spec 5: Agent Layer
  - Spec 6: Stateless Chat API
  - Spec 7: ChatKit Frontend
- Specs MUST NOT overlap responsibilities
- If a feature crosses layers, it MUST be broken into multiple specs

### VIII. Database Integrity Rules

All database models MUST use SQLModel with explicit ownership and
timestamps.

**Rationale**: Enforcing ownership at the model level prevents
data leakage between users and ensures auditability.

**Enforcement**:
- All models MUST use SQLModel
- All models MUST use explicit relationships
- All models MUST enforce `user_id` ownership
- All models MUST support conversation resume after restart
- All models MUST include `created_at` and `updated_at` timestamps
- No business logic may exist inside models

### IX. Error Handling Standards

All layers MUST return structured JSON errors and MUST NOT leak
implementation details.

**Rationale**: Consistent error handling prevents information
disclosure, enables client-side error recovery, and provides
a uniform developer experience.

**Enforcement**:
- All layers MUST return structured JSON errors
- All layers MUST NOT leak stack traces
- All layers MUST handle "task not found" gracefully
- All layers MUST handle invalid JWT gracefully
- All layers MUST handle invalid tool input gracefully
- Agent MUST transform tool errors into user-friendly responses

### X. Natural Language Command Interpretation

The Agent MUST correctly map natural language intents to
deterministic tool calls.

**Rationale**: Reliable intent mapping is the core user experience.
Hallucinated operations erode trust and may corrupt data.

**Enforcement**:
- Create intents MUST map to `add_task`
- List intents MUST map to `list_tasks`
- Complete intents MUST map to `complete_task`
- Delete intents MUST map to `delete_task`
- Update intents MUST map to `update_task`
- Ambiguous requests MUST trigger clarification, not hallucination

### XI. Development Workflow (Mandatory)

All development MUST follow the Agentic Dev Stack workflow.

**Rationale**: Spec-first development ensures every implementation
is traceable, reviewable, and reproducible by AI agents.

**Enforcement**:
1. Write spec
2. Generate plan
3. Break into tasks
4. Implement via Claude Code
5. Review iterations
- Manual coding outside this workflow is forbidden
- Prompts, iterations, and reasoning MUST be reviewable

### XII. Prohibited Practices

The following practices are unconditionally prohibited.

**Rationale**: This explicit deny-list prevents the most common
architectural violations that would compromise system integrity.

**Enforcement** - The system MUST NOT:
- Store state in memory
- Mix MCP and Agent responsibilities
- Hardcode user IDs
- Perform direct DB writes from Agent
- Use cookie-based backend auth
- Rely on implicit session state
- Skip spec before implementation

### XIII. Scalability Guarantees

The system architecture MUST support stateless horizontal scaling.

**Rationale**: Cloud-native deployment requires that any instance
can handle any request without relying on local state.

**Enforcement**:
- MUST support horizontal scaling
- MUST survive container restarts
- MUST work in serverless environments
- MUST NOT require sticky sessions

### XIV. Determinism Requirement

All tool actions MUST be deterministic and traceable.

**Rationale**: Deterministic operations enable debugging,
auditing, and reliable replay of agent decisions.

**Enforcement**:
- Same input MUST produce same output
- No hidden side effects
- No hidden state
- Agent decisions MUST be traceable via `tool_calls` log

### XV. Deliverable Structure

The repository MUST follow a standard directory layout.

**Rationale**: Consistent structure enables AI agents and human
developers to navigate the codebase predictably.

**Enforcement** - Repository MUST contain:
- `/frontend` - Next.js application
- `/backend` - FastAPI application
- `/specs` - Feature specifications
- `/migrations` - Database migrations
- `README.md` - Project documentation
- Specs MUST be versioned and phase-labeled

## Technology Standards (Hard Constraints)

### Frontend

| Constraint | Value |
|------------|-------|
| Framework | Next.js 16+ (App Router) |
| Language | TypeScript 5.x (strict mode) |
| UI Library | React 18+ |
| Authentication | Better Auth |
| Database Access | PROHIBITED - frontend MUST NOT access database |
| Backend Logic | PROHIBITED - frontend MUST NOT contain business logic |

### Backend

| Constraint | Value |
|------------|-------|
| Framework | Python FastAPI |
| ORM | SQLModel |
| Database | Neon Serverless PostgreSQL |
| Architecture | Stateless REST API |
| Agent SDK | OpenAI Agents SDK |
| MCP SDK | Official MCP SDK |
| Auth Tokens | PyJWT (HS256) |

### Authentication

| Constraint | Value |
|------------|-------|
| Provider | Better Auth |
| Token Format | JWT (HS256) |
| Shared Secret | Environment variable `BETTER_AUTH_SECRET` |
| Backend Validation | Every protected endpoint |

## Architecture Constraints

1. **Layered Access**: Each layer MUST only communicate with adjacent layers
2. **Service Separation**: Frontend and backend are separate services
3. **Communication Protocol**: Communication occurs only via HTTP REST
4. **Unidirectional Calls**: Backend MUST NOT call frontend
5. **Data Access**: Frontend MUST NOT access database directly
6. **Secret Management**: Secrets MUST be injected via environment variables only
7. **State Storage**: All persistent state MUST reside in the database

## Security Requirements

| Requirement | Implementation |
|-------------|----------------|
| Authentication | Every API endpoint requires a valid JWT |
| Missing Token | Requests without JWT return 401 Unauthorized |
| Cross-User Access | Attempts return 403 Forbidden |
| Token Expiration | JWT expiration MUST be enforced |
| Secret Storage | No hardcoded secrets in source code |
| Identity Source | JWT payload is sole identity authority |

## Quality Standards

### Code Quality
- Clear separation of concerns between layers
- Predictable, consistent error handling
- No unused endpoints, functions, or dead code
- Type safety enforced (TypeScript strict, Python type hints)
- All tool outputs MUST match declared schema

### Spec Quality
- Requirements MUST be testable
- In-scope and out-of-scope MUST be explicit
- Acceptance criteria MUST be verifiable
- Edge cases MUST be documented
- Each spec MUST define exactly one architectural boundary

## Governance

### Amendment Process
1. Proposed changes MUST be documented with rationale
2. Impact analysis MUST identify affected specs and implementations
3. Approval requires explicit user consent
4. Migration plan required for breaking changes
5. This constitution MUST NOT change unless explicitly renegotiated

### Compliance
- All PRs MUST verify compliance with constitution principles
- Code reviews MUST check for principle violations
- All `/sp.specify`, `/sp.plan`, and `/sp.tasks` documents MUST
  conform to this constitution
- Any deviation requires amendment via this governance process

### Versioning Policy
- MAJOR: Backward-incompatible principle changes or removals
- MINOR: New principles or sections added
- PATCH: Clarifications, wording fixes, non-semantic refinements

**Version**: 2.0.0 | **Ratified**: 2026-02-05 | **Last Amended**: 2026-02-16
