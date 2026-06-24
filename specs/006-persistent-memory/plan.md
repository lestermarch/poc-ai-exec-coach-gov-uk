# Implementation Plan: Persistent Memory — Sessions, Summaries & Actions (006)

**Branch**: `006-persistent-memory` | **Date**: 2026-06-24 | **Spec**: [spec.md](./spec.md)

## Summary

Persist the coaching relationship in **Azure Cosmos DB (serverless, keyless)**. Each session is its
own Foundry conversation plus durable records; **Cosmos is the source of truth** for sessions,
messages, summaries, and actions. A bounded **memory layer** (open actions + recent summaries) is
injected into new sessions so the coach follows up commitments (Principle IV). A new domain
`CoachStore` protocol (in-memory + Cosmos impls) replaces the thread-centric `MemoryStore`;
conversation-id ownership moves into the store and the LLM client becomes stateless. A
`current_user` seam centralises identity (demo user now; Entra in 007). Offline fallback keeps the
54 tests green.

## Design decisions (post-critique)

Binding, from the rubber-duck review:

1. **Cosmos is the source of truth.** Containers: `sessions`, `actions`, `messages` — partitioned by
   `/user_id`. The history UI and summarisation read from Cosmos, not Foundry conversation retrieval.
   The Foundry conversation is execution state only.
2. **`CoachStore` protocol** (not a stretched `MemoryStore`): `create_session`, `get_session`,
   `list_sessions`, `record_message`, `get_messages`, `close_session_once`, `list_recent_summaries`,
   `list_open_actions`, `mark_action_done`, `reset_user`. Impls: `InMemoryCoachStore`,
   `CosmosCoachStore` (azure-cosmos lazily imported in the Cosmos impl/factory).
3. **Conversation-id ownership in the store.** The session record holds `foundry_conversation_id`.
   The LLM client becomes stateless: `complete(system_prompt, messages, *, conversation_id)`. No
   durable id lives in process memory (fixes multi-replica drift; satisfies FR-002).
4. **`current_user` seam now.** The API derives the user server-side; it MUST NOT accept a
   trust-bearing `user_id` from the client. `session_id` is an opaque handle always looked up under
   `current_user`; `foundry_conversation_id`/`thread_id` are never returned to the client. Missing
   ownership → 404, never fallback-create.
5. **Idempotent close.** `close_session_once(session_id)`: deterministic `action_id = act-<session_id>`;
   persist the commitment/action **before** best-effort summary/title; closing an already-closed
   session returns the existing action/summary. Fields: `close_status`, `summary_status`,
   `summary_error`.
6. **Best-effort summary/title.** Commitment capture + close are primary; summary/title are
   best-effort (`title = "Untitled session"`, `summary_status = failed` on error). The summary prompt
   forbids bare-metric restatement (Principle I); it runs through the eval `mentions_metric` guard.
7. **Curated, bounded memory context.** Inject at most N open actions (latest first) + M recent
   summaries; instruct the coach to follow up the most recent/relevant commitment first, not
   enumerate. Bounded query: `TOP N WHERE status='open' ORDER BY created_at DESC`.
8. **Reset** deletes/tombstones the user's sessions/actions/messages in Cosmos (per-user only),
   best-effort deletes Foundry conversations, and never reuses ids.
9. **Eval invariant**: each *completed session* creates exactly **one** new action; the user may
   accumulate many open actions; the next session follows up the latest/relevant one. Tests encode
   this.
10. **Constitution note**: "one persistent per-user memory/thread" (Principle V) is reinterpreted as
    the **app-owned memory layer** (durable summaries + actions) plus per-session conversations —
    avoids unbounded Foundry context, makes sessions navigable, preserves continuity. Documented
    here; a constitution amendment can follow if desired.

## Technical Context

- **Language**: Python 3.12 (backend); Node/Express (frontend).
- **New deps** (optional `data` extra; lazy): `azure-cosmos>=4.7`, `azure-identity`.
- **Storage**: Cosmos DB serverless, SQL API, `disableLocalAuth: true`; managed-identity data-plane
  access via a **Cosmos SQL role assignment** (Built-in Data Contributor) — NOT standard RBAC.
- **Config**: `COSMOS_ENDPOINT`, `COSMOS_DATABASE` (default `execcoach`). Unset → in-memory store.
- **Testing**: pytest. New store tests run against `InMemoryCoachStore`; Cosmos verified live.

## Constitution Check

| # | Principle | Compliance |
|---|-----------|------------|
| IV | Behaviour change | Durable actions + summaries + follow-up = the loop made real; one new action per completed session. |
| V | One agent, memory | One agent; per-session conversations + an app-owned durable memory layer (reinterpretation documented). |
| VI | Provider boundary | Unchanged. |
| VII | Data stewardship | Keyless Cosmos (managed identity, disableLocalAuth); per-user isolation; no client-supplied ids; reset; no secrets. |

**Result**: PASS (with the Principle V reinterpretation documented above).

## Project Structure

```text
backend/src/store/
├── base.py            # CoachStore protocol + domain models (Session, Action, Message)
├── memory_store.py    # InMemoryCoachStore (offline/tests)
├── cosmos_store.py    # CosmosCoachStore (lazy azure-cosmos)
└── factory.py         # get_store(): Cosmos when COSMOS_ENDPOINT set, else in-memory
backend/src/agent/
├── coach_agent.py     # uses CoachStore + current_user; conversation_id from store
├── foundry_client.py  # stateless: complete(..., conversation_id=...)
└── current_user.py    # current_user seam (demo now; Entra later)
infra/cosmos.bicep     # Cosmos account/db/containers + SQL data-plane role for the identity
frontend/app/...       # past-sessions nav; commitments page; dashboard surfacing
```

## Phase 1 — Deliverables

1. **`CoachStore` protocol + domain models** + `InMemoryCoachStore` + factory + `current_user` seam.
2. **Refactor** `coach_agent` to use the store (sessions, messages, actions, summaries) and
   `current_user`; make `FoundryLLMClient.complete` take `conversation_id`.
3. **Cosmos infra** (`cosmos.bicep`): account/db/containers + SQL role assignment; deploy.
4. **`CosmosCoachStore`** (lazy SDK) implementing the protocol; factory switch.
5. **Summaries + idempotent close + curated memory injection.**
6. **Endpoints**: `GET /api/sessions`, `GET /api/sessions/{id}`, `GET /api/actions`,
   `POST /api/actions/{id}/done` — all scoped to `current_user`, no client ids.
7. **Frontend**: past-sessions list/review, "Your commitments" page + dashboard surfacing + mark-done.
8. **Tests**: store protocol (in-memory), idempotent close, isolation, memory-context bounds, eval
   invariant; live Cosmos smoke; deploy.

## Implementation strategy (for /speckit.tasks)

1. Store protocol + in-memory impl + current_user + refactor coach_agent/foundry_client (offline,
   tests green). 2. Cosmos infra + CosmosCoachStore + factory + live smoke. 3. Summaries + idempotent
   close + memory injection. 4. Endpoints. 5. Frontend memory UI. 6. Deploy + verify persistence
   across restart.

## Risks & mitigations

- **Cosmos data-plane RBAC** (SQL role, not RBAC) → explicit role assignment in bicep; verify.
- **Drift between Cosmos/Foundry/in-proc** → store owns conversation_id; LLM client stateless.
- **Partial close failure** → idempotent close; commitment before best-effort summary.
- **Prompt bloat / nagging** → bounded, curated memory context; follow-up-most-relevant instruction.
- **Offline suite** → lazy SDK imports; in-memory store is the default when unconfigured.

## Complexity Tracking

> No violations beyond the documented Principle V reinterpretation. Table intentionally empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|--------------------------------------|
| — | — | — |
