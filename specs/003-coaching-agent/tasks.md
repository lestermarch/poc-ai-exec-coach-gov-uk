# Tasks: Coaching Agent — Definition, Tooling & Live Interfaces (003)

**Input**: Design documents from `specs/003-coaching-agent/`

**Prerequisites**: plan.md, spec.md, research.md

**Tests**: INCLUDED. Offline unit tests (deterministic, no cloud) gate every change; live smoke
tests (operator-run, skipped without Foundry env) assert coaching quality via the existing eval
harness.

**Binding design decisions** (from plan.md, post-critique): one runtime path (in-process
`FoundryChatClient`); deterministic per-turn Work-IQ injection (tool is secondary); Voice Live reuses
the same prompt composition + Work-IQ + memory; server-side conversation ids only; keyless throughout.

## Format: `[ID] [P?] [Story] Description`

## Path Conventions

`backend/src/`, `backend/scripts/`, `backend/tests/` at repo root.

---

## Phase 1: Setup

- [ ] T001 Add optional dependency extras to `backend/pyproject.toml`: `foundry` (`azure-ai-projects>=2.2.0`, `agent-framework-foundry>=1.8,<2`, `azure-identity>=1.17`) and `voice` (`azure-ai-voicelive[aiohttp]>=1.2`). Not installed by default.
- [ ] T002 [P] Create `backend/scripts/` package dir and `backend/src/agent/__init__.py` exports as needed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared grounding + memory plumbing every story depends on.

- [ ] T003 Fix `backend/src/agent/foundry_client.py`: import `Agent` (not `ChatAgent`) from `agent_framework`; keep lazy imports; keep the `complete(system_prompt, messages, thread_id)` seam.
- [ ] T004 Extend `backend/src/agent/memory.py`: add `user_id → conversation_id` mapping (get/create/reset) alongside the existing `thread_id` and standing commitment; commitments remain the sole source of truth.
- [ ] T005 [P] Add per-session quality counters (questions asked, current topic) to support live Principle II checks; expose a helper the runtime updates each turn.

**Checkpoint**: Foundation compiles; offline suite still green.

---

## Phase 3: User Story 3 — Work-IQ as a swappable tool (Priority: P1)

**Goal**: Week signals reach the agent through the provider boundary — deterministically per turn,
plus an optional function tool.

**Independent Test**: Tool returns the mock profile via `WorkIQProvider`; alternative provider needs
no agent change; no-data path degrades gracefully.

### Tests for User Story 3

- [ ] T006 [P] [US3] Unit test `backend/tests/unit/test_workiq_tool.py`: `get_week_profile` returns the mock profile JSON; honours backend-supplied `user_id`; None/no-data path returns an empty-signal marker.

### Implementation for User Story 3

- [ ] T007 [US3] Implement `backend/src/agent/workiq_tool.py`: `@tool get_week_profile(user_id)` over `WorkIQProvider` (backend-supplied user_id, arg validation, timeout, graceful empty). Secondary to deterministic injection.
- [ ] T008 [US3] Ensure deterministic grounding in `backend/src/agent/coach_agent.py`: fetch the week profile via the provider every turn and inject via `compose_system_prompt` (already the offline behaviour) — confirm the live path uses the same composition.

**Checkpoint**: Work-IQ grounding works offline and is provider-swappable.

---

## Phase 4: User Story 1 + 5 — Deployed agent, live, one-agent stances (Priority: P1) 🎯 MVP

**Goal**: A single agent runs live against Foundry, grounded in Work-IQ, reflecting signals as
questions; stances modulate per turn on the same agent.

**Independent Test**: A live coaching turn invokes grounding and returns a question-led reply (eval
gate passes); changing stance changes style on the same agent/thread.

### Tests for User Story 1/5

- [ ] T009 [P] [US1] Unit test `backend/tests/unit/test_client_selection.py` (extend): Foundry client selected when env set, Echo otherwise; constructed lazily (no SDK/network).
- [ ] T010 [P] [US1] Integration smoke `backend/tests/integration/test_live_agent.py` (skipped without `FOUNDRY_PROJECT_ENDPOINT`): one live turn; assert `evaluate_turn()` → has_question, not bare-metric, ≤1 suggestion.

### Implementation for User Story 1/5

- [ ] T011 [US1] Implement the live run loop in `foundry_client.py`: in-process `Agent` over `FoundryChatClient` with the composed per-turn system prompt; per-user server-side conversation from `memory.py` (`conversation_id`); managed-identity credential; no key fallback.
- [ ] T012 [US1] Register script `backend/scripts/deploy_agent.py`: idempotent `project.agents.create_version("exec-coach", PromptAgentDefinition(model='gpt-4o', instructions=<base>, tools=[FunctionTool(get_week_profile schema)]))`; prints id/version; visibility/publish only (not the runtime path).
- [ ] T013 [US5] Confirm stance/mood modulate per turn on the one agent (compose layers); `/api/coach/turn` uses only the in-process runtime; thread unbroken across stance changes.
- [ ] T014 [US1] Harden `backend/src/api/app.py`: derive `conversation_id`/`thread_id` server-side from `user_id` only (never from the client); clear auth-error surfacing.

**Checkpoint**: Live MVP — deployed agent coaches from Work-IQ with stance modulation.

---

## Phase 5: User Story 2 — Persistent memory & follow-up (Priority: P1)

**Goal**: Per-user conversation thread persists memory; commitments captured and followed up;
users isolated.

**Independent Test**: Second turn reflects the first; returning user's session follows up the prior
commitment; two users isolated.

### Tests for User Story 2

- [ ] T015 [P] [US2] Unit test `backend/tests/unit/test_isolation.py`: two users get distinct conversation ids; commitments never cross users; reset clears one user only.
- [ ] T016 [P] [US2] Integration smoke (skipped without env) `backend/tests/integration/test_memory_followup.py`: turn 2 uses memory from turn 1; end→commitment; new session follows up.

### Implementation for User Story 2

- [ ] T017 [US2] Wire session start/end/reset to the per-user `conversation_id` + standing commitment in `memory.py`; first coach turn of a new session follows up the prior commitment.

**Checkpoint**: US1–US3 + memory — full live text MVP.

---

## Phase 6: User Story 4 — Voice Live role-play (Priority: P2)

**Goal**: Spoken role-play→debrief reusing the same coaching policy.

**Independent Test**: A voice session establishes with the coaching instructions + Work-IQ context;
role-play→debrief; barge-in + single-question turns; session safely closes.

### Tests for User Story 4

- [ ] T018 [P] [US4] Unit test `backend/tests/unit/test_voice_session_config.py`: the session config builder reuses `compose_system_prompt(voice=True)` + injected Work-IQ; sets `ServerVad`/barge-in; max-duration/idle set. (No network — config object only.)

### Implementation for User Story 4

- [ ] T019 [US4] Implement `backend/src/voice/voice_live.py`: managed `azure-ai-voicelive` adapter; reuse the shared instruction composition + deterministic Work-IQ fetch + `MemoryStore`; role-play→debrief phases; `ServerVad`, barge-in; max session duration, idle timeout, explicit close, cleanup on disconnect; managed-identity credential (lazy import).
- [ ] T020 [US4] Add Voice Live endpoints to `backend/src/api/app.py` (start/end/close); persist any debrief commitment via the same `MemoryStore`.

**Checkpoint**: All stories functional.

---

## Phase 7: Polish & Cross-Cutting

- [ ] T021 [P] Write `specs/003-coaching-agent/quickstart.md`: install extras; grant dev principal the account data-plane role (keyless) for local live test; run `deploy_agent.py`; run live chat + voice; reset.
- [ ] T022 [P] Update root `README.md` + `.env.example` for the live-agent + Voice Live paths.
- [ ] T023 Run the full offline suite (001/002/003) confirming the offline fallback is unbroken (SC-006).
- [ ] T024 Operator live verification: deploy the agent, run live chat smoke (eval gates green), establish a voice session; secret-scan (no keys; SC-007).

---

## Dependencies & Execution Order

- Setup (P1) → Foundational (T003–T005) → US3 grounding (T006–T008) → US1/US5 live agent (T009–T014)
  → US2 memory (T015–T017) → US4 Voice Live (T018–T020) → Polish.
- Offline tests gate each phase; live smoke (T010, T016, T024) needs Foundry env + the dev role.

## Parallel opportunities

- T002, T005 in setup/foundational.
- All `[P]` unit tests (T006, T009, T015, T018) author in parallel.
- Voice Live (Phase 6) is independent of memory (Phase 5) once Foundational is done.

## Implementation Strategy

MVP = Foundational + US3 + US1/US5 + US2 (full live text coaching with Work-IQ + memory + stances).
Then US4 Voice Live. Offline-safe work first (lazy imports keep the suite green); live verification
once the dev principal holds the account role.

## Notes

- One runtime path (in-process client); hosted agent is publish-only.
- Deterministic Work-IQ injection is the grounding guarantee; the tool is secondary.
- Voice Live = same policy, separate transport.
- Server-side conversation ids only; keyless throughout; no key fallback.
