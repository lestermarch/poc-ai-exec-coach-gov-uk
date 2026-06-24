# Tasks: Persistent Memory — Sessions, Summaries & Actions (006)

**Input**: Design documents from `specs/006-persistent-memory/`

**Tests**: INCLUDED. Offline store tests (in-memory) gate every change; live Cosmos + deploy smoke
verify durability across restart. Binding design decisions are in plan.md (post-critique).

## Phase 1: Foundational — store abstraction & seam (offline; keeps 54 tests green)

- [ ] T001 Define `backend/src/store/base.py`: `CoachStore` Protocol + domain models (`Session`, `Action`, `Message`) with the methods from plan D2.
- [ ] T002 Implement `backend/src/store/memory_store.py` (`InMemoryCoachStore`): durable-shaped in-memory impl (sessions/actions/messages dicts; idempotent `close_session_once`; bounded `list_open_actions`/`list_recent_summaries`; per-user `reset_user`).
- [ ] T003 [P] `backend/src/store/factory.py`: `get_store()` → Cosmos when `COSMOS_ENDPOINT` set, else in-memory (lazy import of the Cosmos impl).
- [ ] T004 [P] `backend/src/agent/current_user.py`: `current_user()` seam returning a demo user (id + display name); single source of identity.
- [ ] T005 Make `FoundryLLMClient.complete` stateless: `complete(system_prompt, messages, *, conversation_id)`; remove the in-process thread→conversation map; add `create_conversation()`.
- [ ] T006 Refactor `backend/src/agent/coach_agent.py` to use `CoachStore` + `current_user`: create session (+ conversation) on start; record messages; idempotent close with one action + best-effort summary; inject curated memory context (open actions + recent summaries) each turn.
- [ ] T007 [P] Unit tests `backend/tests/unit/test_store.py`: create/get/list sessions; record/get messages; idempotent close (one action per closed session, deterministic id); bounded open-actions; isolation; reset-per-user.
- [ ] T008 [P] Update existing tests for the new seam (coach_agent/app) so the offline suite stays green (no client-supplied user_id; session_id as handle).

**Checkpoint**: Offline app uses the durable-shaped store; all tests pass; no behaviour regression.

## Phase 2: Cosmos infra & store

- [ ] T009 `infra/cosmos.bicep`: Cosmos DB account (serverless, SQL API, `disableLocalAuth: true`), database `execcoach`, containers `sessions`/`actions`/`messages` (partition `/user_id`), and a **SQL role assignment** granting the app identity `Cosmos DB Built-in Data Contributor`. Compile.
- [ ] T010 Deploy `cosmos.bicep` to `rg-execcoach-poc`; output the account endpoint.
- [ ] T011 Implement `backend/src/store/cosmos_store.py` (`CosmosCoachStore`): azure-cosmos lazily imported; managed-identity credential; implements the protocol; bounded queries with partition key; idempotent close.
- [ ] T012 [P] Add the `data` extra to `backend/pyproject.toml` (`azure-cosmos`, `azure-identity`).
- [ ] T013 Live smoke `backend/tests/integration/test_cosmos.py` (skipped without `COSMOS_ENDPOINT`): create→get→list→close→reset round-trip; isolation.

**Checkpoint**: Durable store works live; offline still falls back.

## Phase 3: Summaries, memory injection, endpoints

- [ ] T014 Summary + title generation at close (best-effort; `summary_status`; no-bare-metric guard via eval `mentions_metric`).
- [ ] T015 Curated memory-context composition (bounded open actions latest-first + recent summaries; follow-up-most-relevant instruction) injected via `compose_system_prompt`/a memory preamble.
- [ ] T016 Endpoints in `backend/src/api/app.py` (all scoped to `current_user`; no client ids): `GET /api/sessions`, `GET /api/sessions/{id}` (with messages), `GET /api/actions`, `POST /api/actions/{id}/done`. Stop returning `thread_id`.
- [ ] T017 [P] Integration tests: live agent follow-up after restart (open action raised); one-new-action-per-completed-session eval invariant.

**Checkpoint**: Backend delivers durable sessions/actions/summaries + follow-up.

## Phase 4: Frontend memory UI

- [ ] T018 Past sessions: `routes/sessions.js` + `views/sessions.njk` (list: title + summary + date; open one to review messages) in the GDS style; add to service navigation.
- [ ] T019 Commitments page: `routes/commitments.js` + `views/commitments.njk` (list actions with status; mark done via `POST /api/actions/{id}/done`); GDS components (`govukTag` for status).
- [ ] T020 [P] Surface open commitments on the dashboard (a hooks-style section linking into the coach to follow up).
- [ ] T021 [P] Update the frontend api-client + session handling: derive user server-side (no client user_id); use `session_id` handle only.

## Phase 5: Deploy & verify

- [ ] T022 Rebuild images (`az acr build`) and redeploy; set `COSMOS_ENDPOINT` on the backend container; grant the identity the Cosmos data role (infra).
- [ ] T023 Verify live: complete a session → restart/redeploy backend → returning session follows up the open commitment; past sessions + commitments visible; two-user isolation; secret-scan (SC-001..006).

## Dependencies & Order

Foundational (T001–T008) → Cosmos infra/store (T009–T013) → summaries/injection/endpoints
(T014–T017) → frontend (T018–T021) → deploy/verify (T022–T023). Offline tests gate each phase.

## Notes

- Cosmos is the source of truth (incl. messages); Foundry conversation is execution state.
- Store owns `foundry_conversation_id`; LLM client is stateless; no durable id in process memory.
- `current_user` seam now; Entra ID identity arrives in 007 by swapping that seam only.
- Keep all new SDK imports lazy so the offline suite runs without Cosmos.
