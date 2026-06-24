# Tasks: Executive Coaching Agent (POC)

**Input**: Design documents from `specs/001-exec-coach-poc/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: INCLUDED. The constitution (Development Workflow & Quality Gates) requires coaching
quality to be evaluable from transcripts and the provider boundary to be contract-tested, so
test tasks are first-class here.

> ## Progress (implementation session)
>
> **Done & verified (38 passing tests):** T001–T002, T004–T018 (Setup + the Foundry-independent
> Foundational core: provider boundary + mock + contract tests; stance/mood/voice prompt
> composition + tests; per-user memory + tests; single-agent abstraction + architecture tests;
> transcript-eval harness + tests), T019 BFF skeleton, plus the session endpoints T035–T037 and
> the demo-transcript eval T047. The offline BFF proves the US3 commitment→follow-up loop.
>
> **Partial:** T012 (single `CoachAgent` done; live Foundry wiring is an isolated seam in
> `agent/foundry_client.py`). US1/US2 logic exists via the coach-turn path; dedicated US1/US2
> integration tests (T021–T022, T027–T028) and UI tasks remain.
>
> **Pending (need a live Foundry env or frontend build):** T003 + all `frontend/` UI tasks,
> T044–T046 Voice Live, and the remaining per-story integration/contract tests.

**Organization**: Tasks are grouped by user story. Phase 2 (Foundational) is the one-agent /
provider / memory / eval core that every story depends on.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependency on incomplete tasks).
- **[Story]**: US1–US5 from spec.md. Setup/Foundational/Polish carry no story label.

## Path Conventions

Web app per plan.md: `backend/src/`, `backend/tests/`, `frontend/src/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and structure.

- [ ] T001 Create the project structure per plan.md (`backend/src/{agent,signals,voice,eval,api}`, `backend/tests/{contract,integration,unit}`, `frontend/src/{pages,components,services}`).
- [ ] T002 Initialize the Python backend: `backend/pyproject.toml` (Python 3.12, FastAPI, Foundry/Azure AI SDK, pytest) with a `[project.optional-dependencies] dev` group.
- [ ] T003 [P] Initialize the frontend (Vite + React + TypeScript) in `frontend/` with a dev script.
- [ ] T004 [P] Configure backend linting/formatting (ruff + black) in `backend/pyproject.toml`.
- [ ] T005 [P] Add `.env.example` at repo root documenting `FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_AGENT_MODEL`, `FOUNDRY_VOICE_LIVE_ENDPOINT`, `WORKIQ_PROVIDER`, `DEMO_USER_ID` (no secrets).

**Checkpoint**: Project skeleton builds; tests can run (empty).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The one-agent / provider / memory / eval core. **No user story can begin until
this is complete.** This phase protects the locked architecture (Principle V) and the
provider boundary (Principle VI).

### Signals provider boundary (Principle VI)

- [ ] T006 [P] Define `WeekProfile` model and the `WorkIQProvider` Protocol in `backend/src/signals/provider.py` per `contracts/workiq-provider.md`.
- [ ] T007 [P] Add the mock fixture `backend/src/signals/fixtures/week_profile.json` (meeting_count, meeting_fragmentation, focus_blocks_60min_plus, time_balance, recurring_attendees, after_hours_load, accepted_vs_declined_ratio).
- [ ] T008 Implement `MockWorkIQProvider` (reads the fixture; returns `None` gracefully) in `backend/src/signals/mock_provider.py`.
- [ ] T009 [P] Contract test for the provider in `backend/tests/contract/test_workiq_provider.py` (all fields present + ranges; time_balance sums ≈1.0; alternative impl accepted; None path) per `contracts/workiq-provider.md`.

### Single coaching agent + prompt composition (Principle V, I–III)

- [ ] T010 [P] Author prompt fragments in `backend/src/agent/prompts/` (`base.md` = four optimisation principles as hard rules; `stance_{stoic,listener,strategist,mentor}.md`; `mood_{overloaded,balanced,isolated}.md`; `voice.md`).
- [ ] T011 Implement stance/mood/voice/signal prompt composition in `backend/src/agent/stance.py` (layered builder per research.md R3; affordance→stance map).
- [ ] T012 Implement the singleton `CoachAgent` factory/config in `backend/src/agent/coach_agent.py` (ONE `agent_id`; wraps the Foundry Agent Service client; same identity for text + voice).
- [ ] T013 [P] Unit test prompt composition in `backend/tests/unit/test_stance_composition.py` (base rules invariant across all stances; mood layered; voice layer only in voice; no-signal path).
- [ ] T014 [P] Architecture test asserting a single agent identity in `backend/tests/unit/test_single_agent.py` (one `agent_id`; no per-stance/per-modality agent construction).

### Persistent memory (Principle IV, VII)

- [ ] T015 Implement per-user memory in `backend/src/agent/memory.py` (map `user_id→thread_id`; store/read `standing_commitment`; `stance_history`; reset/clear; per-user isolation).
- [ ] T016 [P] Unit test memory isolation + reset in `backend/tests/unit/test_memory.py` (no cross-user leakage; reset wipes thread/commitment).

### Coaching-quality eval harness (Quality Gates)

- [ ] T017 [P] Implement transcript checks in `backend/src/eval/transcript_checks.py` (question detection; bare-metric; Q:S ratio; non-exempt-turn-without-question; suggestion counting; advice-gating by topic; one-commitment-per-completed-session; next-session follow-up) per research.md R4.
- [ ] T018 [P] Unit tests for every eval check in `backend/tests/unit/test_eval_checks.py` (positive + negative transcript fixtures per rule).

### BFF skeleton

- [ ] T019 Create the FastAPI app skeleton + config loading (env, `WORKIQ_PROVIDER` selection) in `backend/src/api/app.py` (routes added per story).
- [ ] T020 [P] Frontend BFF client + app shell/routing in `frontend/src/services/bff.ts` and `frontend/src/pages/App.tsx`.

**Checkpoint**: One agent, provider boundary, memory, and eval harness exist and are tested.
User stories can now proceed (P1 stories in parallel if staffed).

---

## Phase 3: User Story 1 — Reflect on my week as questions, not a report (Priority: P1) 🎯 MVP

**Goal**: The coach reasons from the mock week profile and reflects signals back **only as
questions**; never a bare metric.

**Independent Test**: Pick a stance + mood, open the coach with the loaded profile; confirm
every signal reference carries a reflective question and no bare-metric turns occur.

### Tests for User Story 1

- [ ] T021 [P] [US1] Contract test for `POST /api/coach/turn` in `backend/tests/contract/test_coach_turn.py` (response shape + `quality` flags) per `contracts/coach-turn.md`.
- [ ] T022 [P] [US1] Integration test in `backend/tests/integration/test_reflection.py`: a turn referencing a metric always includes a question; Q:S ratio ≥ 1.0; no bare-metric turn (uses eval harness).

### Implementation for User Story 1

- [ ] T023 [US1] Implement the coach-turn service in `backend/src/agent/coach_agent.py` (compose prompt with signal context; run the agent turn; attach `quality` via eval checks).
- [ ] T024 [US1] Wire `POST /api/coach/turn` in `backend/src/api/app.py` (validate stance/mood; fetch profile via provider; return reply + quality).
- [ ] T025 [P] [US1] Text chat pane in `frontend/src/components/ChatPane.tsx` + coach page wiring.
- [ ] T026 [US1] Enforce reflection in `backend/src/agent/prompts/base.md` and a post-generation guard that flags/repairs bare-metric replies.

**Checkpoint**: US1 works independently — the MVP coaching loop reflects signals as questions.

---

## Phase 4: User Story 2 — One coach, the stance I need today (Priority: P1)

**Goal**: One agent flexes between stances by selection and may suggest a shift, without losing
the thread.

**Independent Test**: Start in one stance, switch mid-conversation; observe style change with
continuous memory/thread.

### Tests for User Story 2

- [ ] T027 [P] [US2] Integration test in `backend/tests/integration/test_stance_switch.py`: stance change mid-session keeps `session_id`/thread; style observably differs; Listener validates before advising; Strategist pushes to action but still asks a question.
- [ ] T028 [P] [US2] Unit test stance-shift heuristic in `backend/tests/unit/test_stance_shift.py` (distress in action stance → `suggested_stance_shift` set; thread unchanged).

### Implementation for User Story 2

- [ ] T029 [US2] Implement stance selection + mid-session change in the coach-turn path (same thread) in `backend/src/agent/coach_agent.py`.
- [ ] T030 [US2] Implement the proactive stance-shift heuristic in `backend/src/agent/stance.py` (returns a suggestion; never auto-switches the thread).
- [ ] T031 [P] [US2] Stance picker UI ("How should I show up today?": Challenge me / Just listen / Help me think / Steady me) in `frontend/src/components/StancePicker.tsx` + landing page.
- [ ] T032 [P] [US2] Week check-in UI (Overloaded / Balanced / Isolated → mood) in `frontend/src/components/MoodCheckin.tsx`.

**Checkpoint**: US1 + US2 work independently.

---

## Phase 5: User Story 3 — Close the loop with a commitment, picked up next time (Priority: P1)

**Goal**: Each completed session captures exactly one commitment; the next session follows up.

**Independent Test**: End a session (commitment captured); start a new session as the same
user; coach opens by following up.

### Tests for User Story 3

- [ ] T033 [P] [US3] Integration test in `backend/tests/integration/test_commitment_loop.py`: explicit close captures exactly one commitment; next session's first coach turn references it; abandoned session captures none.
- [ ] T034 [P] [US3] Contract test for session lifecycle in `backend/tests/contract/test_session.py` (start/end/reset) per `contracts/session.md`.

### Implementation for User Story 3

- [ ] T035 [US3] Implement `POST /api/session/start` (reuse thread; surface follow-up) in `backend/src/api/app.py` + `memory.py`.
- [ ] T036 [US3] Implement `POST /api/session/end` (coach wrap-up; capture exactly one commitment; persist as standing) in `backend/src/api/app.py` + `coach_agent.py`.
- [ ] T037 [US3] Implement `POST /api/session/reset` (wipe thread/commitment for the user) in `backend/src/api/app.py` + `memory.py`.
- [ ] T038 [P] [US3] Session controls UI (start, end-session, reset) in `frontend/src/components/` and coach page.

**Checkpoint**: US1–US3 (full P1 MVP) work independently.

---

## Phase 6: User Story 4 — Tiles that start conversations, not readouts (Priority: P2)

**Goal**: 3–4 conversation-hook tiles (meetings, focus blocks, time balance, briefing) open the
coach pre-loaded with that signal; never static readouts.

**Independent Test**: Tap each tile → coach opens with that signal as context and a reflective
opening question; no standalone metric screen.

### Tests for User Story 4

- [ ] T039 [P] [US4] Integration test in `backend/tests/integration/test_hooks.py`: each hook (incl. briefing) opens a coach turn with signal context and an opening question; briefing is derived from the same profile (not a report).

### Implementation for User Story 4

- [ ] T040 [US4] Implement hook → coach context mapping in `backend/src/agent/coach_agent.py` (`opened_hook` builds the opening reflective question from the profile; briefing-as-hook).
- [ ] T041 [P] [US4] Conversation-hook tiles UI in `frontend/src/components/ConversationTile.tsx` + dashboard (tappable; numbers not foregrounded).

**Checkpoint**: US1–US4 work independently.

---

## Phase 7: User Story 5 — Rehearse a hard conversation by voice (Priority: P2)

**Goal**: One Voice Live flow: counterpart role-play → coach debrief, same agent/thread, with
the voice turn rules.

**Independent Test**: Start the role-play, speak with the counterpart, end role-play; coach
debriefs by voice with short single-question turns and graceful interruption.

### Tests for User Story 5

- [ ] T042 [P] [US5] Contract test for the voice endpoints in `backend/tests/contract/test_voice.py` (start/end; same `thread_id` as text) per `contracts/voice-live.md`.
- [ ] T043 [P] [US5] Integration test in `backend/tests/integration/test_voice_roleplay.py`: phase transitions counterpart→debrief; debrief writes to the same thread; debrief obeys coach invariants.

### Implementation for User Story 5

- [ ] T044 [US5] Implement the Voice Live session (role-play→debrief phases; same agent/thread; barge-in + turn-detection settings; voice prompt layer) in `backend/src/voice/voice_live.py`.
- [ ] T045 [US5] Wire `POST /api/voice/roleplay/start` and `/end` in `backend/src/api/app.py`.
- [ ] T046 [P] [US5] Voice call UI (start/stop role-play, live transcript) in `frontend/src/components/VoiceCall.tsx`.

**Checkpoint**: All user stories work independently.

---

## Phase 8: Polish & Cross-Cutting Concerns

- [ ] T047 [P] Add an end-to-end demo transcript fixture and run it through the eval harness in `backend/tests/integration/test_demo_transcript.py` (proves SC-001..SC-005, SC-008 on a full conversation).
- [ ] T048 [P] Update `docs/` and `README.md` run instructions to match the built app.
- [ ] T049 Validate `quickstart.md` end to end (fresh clone → run → demo loop → reset).
- [ ] T050 [P] Secret-scan / `.gitignore` review to confirm no secrets and no real data committed (Principle VII, SC-008).

---

## Dependencies & Execution Order

### Phase dependencies

- **Setup (P1)** → no deps.
- **Foundational (P2)** → depends on Setup; **BLOCKS all user stories**.
- **User Stories (P3–P7)** → depend on Foundational. P1 stories (US1–US3) can proceed in
  parallel; US4/US5 (P2) after foundational, may build on US1.
- **Polish (P8)** → after desired stories complete.

### User story dependencies

- **US1 (P1)**: after Foundational. No dependency on other stories.
- **US2 (P1)**: after Foundational. Shares the coach-turn path with US1 but independently
  testable.
- **US3 (P1)**: after Foundational. Uses memory from Phase 2; independently testable.
- **US4 (P2)**: after Foundational; naturally demos on top of US1's coach turn.
- **US5 (P2)**: after Foundational; reuses the single agent/thread.

### Within each story

- Tests written first and FAIL before implementation.
- Models → services → endpoints → UI.

### Parallel opportunities

- Setup: T003, T004, T005 in parallel.
- Foundational: T006/T007, T009, T010, T013/T014, T016, T017/T018, T020 in parallel where
  marked [P].
- Once Foundational completes, US1/US2/US3 can be staffed in parallel.
- Within a story, all [P] tests and [P] UI components can run in parallel.

---

## Implementation Strategy

### MVP first (P1 stories)

1. Phase 1 Setup → 2. Phase 2 Foundational (critical) → 3. US1 → **validate** → 4. US2 → 5. US3.
   That delivers the full coaching loop: reflect-as-questions, stance flexing, and the
   commitment/memory loop.

### Incremental delivery

Add US4 (conversation-hook tiles) then US5 (Voice Live role-play), each independently
demoable. Finish with Phase 8 polish + full-transcript eval.

---

## Notes

- [P] = different files, no incomplete-task dependency.
- Foundational Phase 2 is deliberately heavy — it is where the locked architecture (one agent,
  provider boundary, memory, eval gates) is established and proven by tests before any story.
- Foundry-dependent tasks (T012, T044) need a live Foundry environment; the provider, prompt
  composition, memory, and eval tasks are fully testable without Foundry.
- Out of scope (roadmap, do not build): networking summaries page, career-path guidance page.
