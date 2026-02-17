---
id: "0002"
title: "Frontend Todo Implementation Plan"
stage: plan
date: 2026-02-06
surface: agent
model: claude-sonnet-4-5-20250929
feature: 003-frontend-todo
branch: 003-frontend-todo
user: developer
command: /sp.plan
labels: ["frontend", "todo", "nextjs", "planning", "architecture"]
links:
  spec: specs/003-frontend-todo/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/003-frontend-todo/plan.md
  - specs/003-frontend-todo/research.md
  - specs/003-frontend-todo/data-model.md
  - specs/003-frontend-todo/quickstart.md
  - specs/003-frontend-todo/contracts/frontend-api-usage.md
tests:
  - null
---

## Prompt

/sp.plan — Spec 3: Frontend Todo Application (Next.js)

## Objective
Implement a responsive, authenticated frontend that allows users to manage todo tasks by consuming the backend API (Spec 2) using the auth system from Spec 1.

---

## Phase 1: App & Auth Setup
- Initialize Next.js 16+ App Router structure
- Configure Better Auth (signup, signin, logout)
- Ensure JWT is accessible for API calls

**Done when**
- Users can authenticate
- Auth state persists across reloads

---

## Phase 2: Route Protection
- Protect task-related routes
- Redirect unauthenticated users to auth pages

**Done when**
- Unauthorized access is blocked
- Authenticated users can navigate freely

---

## Phase 3: API Client Layer
- Create centralized API client
- Automatically attach `Authorization: Bearer <JWT>`
- Handle 401/403 responses globally

**Done when**
- All API calls include JWT
- Auth errors are handled consistently

---

## Phase 4: Task UI Implementation
- Task list view
- Create task form
- Edit task (partial update)
- Delete task
- Toggle completion state

**Done when**
- All CRUD actions work end-to-end
- UI reflects backend state

---

## Phase 5: State, Loading & Errors
- Manage client-side state
- Show loading indicators
- Display error messages for failed requests

**Done when**
- UI is responsive and predictable
- Errors do not break UX

---

## Phase 6: Responsiveness & Validation
- Ensure mobile, tablet, desktop usability
- Validate forms (title max 255 chars)

**Done when**
- UI works across screen sizes
- Client-side validation matches backend rules

---

## Completion Criteria
- Frontend fully integrates with backend
- User isolation preserved
- All Spec 3 acceptance criteria met
- Application ready for end-to-end testing

## Response snapshot

Created comprehensive implementation plan with:
- 8 implementation phases with clear objectives and done-when criteria
- Research findings covering 8 key technical decisions
- Data model with TypeScript types matching API contract
- Quickstart guide with setup and verification steps
- API usage contract documenting all endpoint interactions

Key architectural decisions:
- Next.js middleware for route protection
- React useState + custom hooks for state management
- Inline editing pattern (no modals)
- Pessimistic updates (wait for API confirmation)
- Mobile-first responsive design

All constitution gates passed. No violations requiring justification.

## Outcome

- ✅ Impact: Complete implementation plan ready for /sp.tasks
- 🧪 Tests: N/A (planning phase)
- 📁 Files: 5 files created (plan.md, research.md, data-model.md, quickstart.md, frontend-api-usage.md)
- 🔁 Next prompts: /sp.tasks to generate implementation tasks
- 🧠 Reflection: Leveraged existing Spec 1 infrastructure effectively; no new dependencies needed

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): Constitution Check PASS (all 5 principles verified)
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
