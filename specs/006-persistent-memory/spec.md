# Feature Specification: Persistent Memory — Sessions, Summaries & Actions (POC)

**Feature Branch**: `006-persistent-memory`

**Created**: 2026-06-24

**Status**: Draft

**Input**: User description: "Durable per-user memory in Cosmos DB: persistent sessions with history navigation, conversation summaries at session close, captured actions/commitments with status surfaced on a dashboard page and tracked across sessions, injected as memory context so the coach follows up open commitments"

## Overview

Make the coaching relationship **durable**. Today memory is in-memory and volatile (one commitment,
lost on restart). This feature persists, per user: **sessions** (each its own coaching conversation,
with a generated **summary**), and **actions/commitments** (with status, tracked over time). A
**memory layer** — open actions + recent session summaries — is injected into each new session so
the coach follows up on commitments and tracks progress (Constitution Principle IV, made real).
Users can **navigate past sessions** and see their **commitments** on a dedicated page and on the
dashboard.

Storage is **Azure Cosmos DB (serverless), keyless** (managed identity; `disableLocalAuth: true`) —
our own app store, not the Foundry capability host (which is blocked by the keyless policy and does
not provide action-tracking). Identity is via a single `current_user` seam (a fixed demo user for
now; real Entra ID identity arrives in feature 007).

Boundaries: **003** the live agent; **004** the web app; **006** durable memory + the
sessions/actions surfaces.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - My coaching survives and accumulates (Priority: P1)

A user's sessions, summaries, and commitments persist across restarts and replicas. Returning, the
coach follows up on their **open commitments** and references **what happened before**.

**Why this priority**: This is the behaviour-change loop (Principle IV) made real — the core value.

**Independent Test**: Complete a session (commitment captured, summary stored); restart the backend;
start a new session as the same user; confirm the coach follows up the open commitment and reflects
the prior summary.

**Acceptance Scenarios**:

1. **Given** a completed session, **When** the backend restarts, **Then** the session, its summary,
   and the captured action are still present for that user.
2. **Given** a returning user with an open action, **When** a new session starts, **Then** the
   coach's opening follows up that action before new topics.
3. **Given** two different users, **When** each returns, **Then** their sessions and actions are
   isolated.

---

### User Story 2 - Navigate my past sessions (Priority: P1)

The user sees a list of their past sessions (title, summary, date) and can open one to review it.

**Independent Test**: After several sessions, open a "Past sessions" view; confirm each shows a
title + summary + date and can be opened to see its messages.

**Acceptance Scenarios**:

1. **Given** past sessions, **When** the user opens the history view, **Then** each session shows a
   short title, its summary, and when it happened, most recent first.
2. **Given** a past session, **When** the user opens it, **Then** its conversation is shown
   (read-only review).

---

### User Story 3 - Track my commitments and progress (Priority: P1)

Captured commitments/actions appear on a dedicated "Your commitments" page and are surfaced on the
dashboard. The user can mark one done; the coach brings up open ones in new sessions to track
progress.

**Independent Test**: Capture a commitment; see it as "open" on the commitments page and the
dashboard; mark it done; confirm it is no longer followed up.

**Acceptance Scenarios**:

1. **Given** captured commitments, **When** the commitments page (and dashboard) render, **Then**
   each shows its text and status (open/done), most recent first.
2. **Given** an open commitment, **When** the user marks it done, **Then** its status updates and it
   is no longer raised as a follow-up.
3. **Given** open commitments, **When** a new session starts, **Then** the coach references them to
   track progress.

---

### User Story 4 - A session is summarised at close (Priority: P2)

When a session ends, a short summary is generated and stored with the session.

**Independent Test**: End a session; confirm a 2–3 sentence summary is stored and shown in history.

**Acceptance Scenarios**:

1. **Given** a session with several turns, **When** it ends, **Then** a concise summary is generated
   and persisted on the session.
2. **Given** the summary, **When** it is inspected, **Then** it reflects the conversation without
   bare metrics (consistent with the coaching principles).

---

### Edge Cases

- **Datastore unavailable / not configured**: the app falls back to the in-memory store (offline
  dev/tests) without errors; durability is simply absent until configured.
- **First-ever session**: no prior summaries/actions — the coach opens normally; closing still
  captures an action + summary.
- **Empty/abandoned session**: no commitment/summary required (only explicit close captures them).
- **Long history**: only the most recent N summaries + open actions are injected as context (bounded).
- **User isolation**: one user's sessions/actions never surface to another (partitioned by user).

## Requirements *(mandatory)*

**Persistence**

- **FR-001**: The system MUST persist, per user, **sessions** (id, created/ended, stance, mood,
  title, summary, Foundry conversation id, message count) and **actions** (id, session id, text,
  status open/done, created/updated) in a durable store (Cosmos DB).
- **FR-002**: Persistence MUST survive backend restarts and be correct across multiple replicas
  (no reliance on in-process state for durable data).
- **FR-003**: The store MUST authenticate **keyless** (managed identity); no keys in code/config/
  repo; the account MUST have `disableLocalAuth: true`.
- **FR-004**: Data MUST be partitioned/keyed by user so users are isolated.
- **FR-005**: When the store is not configured, the system MUST fall back to the in-memory store so
  offline dev and the existing test suite still run.

**Sessions & history**

- **FR-006**: Each coaching session MUST be its own record with its own Foundry conversation.
- **FR-007**: Users MUST be able to list their past sessions (title, summary, date) and open one to
  review its conversation.

**Summaries**

- **FR-008**: On explicit session close, the system MUST generate and persist a concise summary of
  the session.

**Actions / commitments**

- **FR-009**: On explicit session close, the captured commitment MUST be persisted as an **action**
  with status `open`.
- **FR-010**: Users MUST be able to view their actions (status open/done) on a dedicated page and on
  the dashboard, and mark an action done.
- **FR-011**: On a new session start, the system MUST inject the user's **open actions** and a bounded
  set of **recent summaries** as memory context so the coach follows up and tracks progress.

**Identity seam**

- **FR-012**: User identity MUST come from a single `current_user` seam (a fixed demo user for now)
  so real Entra ID identity (007) can replace it without touching the memory logic.

**Compatibility**

- **FR-013**: The offline test suite and the EchoLLMClient/in-memory paths MUST keep working; new
  store/SDK imports MUST be lazy.

### Key Entities

- **Session**: a coaching conversation record (per user) with summary + Foundry conversation id.
- **Action (Commitment)**: a small, user-owned action with status, tracked across sessions.
- **Memory context**: open actions + recent summaries injected into a new session.
- **Current user**: the identity seam (demo now, Entra later).

## Success Criteria *(mandatory)*

- **SC-001**: After a backend restart, a returning user's sessions, summaries, and open actions are
  intact, and the coach follows up an open action.
- **SC-002**: A user can list and reopen past sessions (title + summary + date).
- **SC-003**: Commitments appear with status on a page and the dashboard; marking one done removes it
  from follow-ups.
- **SC-004**: Two users' sessions/actions are fully isolated.
- **SC-005**: No keys/secrets; the store is keyless (managed identity); `disableLocalAuth: true`.
- **SC-006**: With the store unconfigured, all existing offline tests still pass.

## Assumptions

- **Cosmos DB serverless**, keyless, in the existing `rg-execcoach-poc`, accessed by the existing
  managed identity (granted the Cosmos data-plane role).
- Each session is a distinct Foundry conversation; cross-session continuity is via the injected
  memory layer (summaries + open actions), not one unbounded conversation.
- A single demo user for now (FR-012 seam); real per-user identity is feature 007 (Entra ID).
- Frontend `express-session` remains in-memory (fine at min-1-replica); the durable truth is the
  backend store. Scaling frontend replicas later would need a shared session store.
- Injected memory context is bounded (recent N summaries + open actions) to control prompt size.
