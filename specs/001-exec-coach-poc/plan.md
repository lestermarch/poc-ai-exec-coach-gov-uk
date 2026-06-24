# Implementation Plan: Executive Coaching Agent (POC)

**Branch**: `001-exec-coach-poc` | **Date**: 2026-06-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-exec-coach-poc/spec.md`

## Summary

Build a demo-scoped executive coach on **Microsoft Foundry**: a single Foundry Agent Service
agent that flexes between four stances via system-prompt modulation, keeps a persistent
per-user memory/thread, reasons from a **mocked Work-IQ** week profile behind a provider
boundary, and is reachable through a text chat pane plus one **Voice Live** role-play /
conversation-prep flow. A thin backend-for-frontend (BFF) mediates between a lightweight web
UI and Foundry, keeping keys/identity server-side. Coaching quality is enforced by
system-prompt design and a lightweight transcript-evaluation harness.

## Technical Context

**Language/Version**: Python 3.12 (backend BFF + agent orchestration + eval harness);
TypeScript with a lightweight web framework for the front end.

**Primary Dependencies**: Microsoft Foundry — **Foundry Agent Service** (single coaching
agent, persistent threads) and **Foundry Voice Live** (real-time speech). Backend uses the
Azure AI / Foundry SDK and a thin web framework (e.g. FastAPI). Front end is a small SPA
(e.g. Vite + React) or equivalent lightweight stack.

**Storage**: Persistent per-user coaching memory via Foundry Agent Service threads where
available; a thin local store (e.g. JSON/SQLite) maps demo user → thread id and holds the
standing commitment. Work-IQ signals come from a local mock fixture (JSON). No database of
record for the POC.

**Testing**: `pytest` for backend, provider boundary, and the transcript-evaluation harness;
front-end component tests as appropriate. The eval harness is the primary guardrail for
constitutional compliance.

**Target Platform**: Web (modern browsers) for the UI; the BFF runs as a small service
(local/containerised) talking to Foundry.

**Project Type**: Web application (frontend + thin backend) integrating a managed agent
platform.

**Performance Goals**: Demo-grade. Text responses feel conversational; Voice Live turns are
low-latency enough for natural role-play (short turns, graceful interruption). No throughput
targets beyond a smooth single-user demo.

**Constraints**: UK public-sector. No real Work-IQ/tenant data; signals only from the mock
fixture. No secrets committed; configuration via environment / Foundry-managed identity.
Per-user memory isolated; clear/reset-memory mechanism for demos. One agent only — never
route to per-stance or per-modality agents.

**Scale/Scope**: One demo user (or a small fixed set). Surfaces: landing/stance picker, week
check-in, conversation-hook tiles (×3–4), text chat, one Voice Live role-play flow.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | How this plan satisfies it | Enforcement |
|---|-----------|----------------------------|-------------|
| I | Reflection over reporting | No metric-only UI; tiles are hooks; system prompt forbids bare metrics; numbers never foregrounded | Prompt rule + eval check "bare-metric-without-question" |
| II | Coaching over recommendations | One-suggestion-per-turn; ≥2 questions since topic start before advice; close with ownership question | Prompt rule + `topicAdviceState` + eval checks |
| III | Questions over answers | 100% non-exempt turns contain a question; track Q:S ratio | Prompt rule + eval ratio + non-exempt-turn check |
| IV | Behaviour change over productivity | Explicit session close → one commitment persisted to memory; next session follows up | Session-close flow + commitment store + eval checks |
| V | One agent, many stances | Single `CoachAgent` config; stance/mood/capability are prompt-context inputs; voice uses same identity/thread | One agent factory; architecture test asserts single agent id |
| VI | Signals behind a provider boundary | `WorkIQProvider` interface + `MockWorkIQProvider`; graceful no-data | Interface + contract test; swap test (SC-006) |
| VII | Public-sector data stewardship | Synthetic demo users; no secrets; per-user isolation; reset-memory | `.gitignore`, env config, isolation test, reset endpoint |

**Result**: PASS (no violations requiring justification). Complexity Tracking below is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-exec-coach-poc/
├── spec.md              # Feature specification (complete)
├── plan.md              # This file (/speckit.plan output)
├── research.md          # Phase 0 output (/speckit.plan)
├── data-model.md        # Phase 1 output (/speckit.plan)
├── quickstart.md        # Phase 1 output (/speckit.plan)
├── contracts/           # Phase 1 output (/speckit.plan) — WorkIQProvider, agent/turn, voice
└── tasks.md             # Phase 2 output (/speckit.tasks — NOT created here)
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── agent/
│   │   ├── coach_agent.py        # Single CoachAgent factory/config (ONE agent)
│   │   ├── stance.py             # Stance + mood → system-prompt composition
│   │   ├── prompts/              # base + stance + mood + voice prompt fragments
│   │   └── memory.py             # per-user thread/commitment persistence + reset
│   ├── signals/
│   │   ├── provider.py           # WorkIQProvider interface (boundary)
│   │   ├── mock_provider.py      # MockWorkIQProvider (reads fixture)
│   │   └── fixtures/week_profile.json
│   ├── voice/
│   │   └── voice_live.py         # Voice Live session: role-play → debrief (same agent)
│   ├── eval/
│   │   └── transcript_checks.py  # Q:S ratio, bare-metric, suggestion, commitment checks
│   └── api/
│       └── app.py                # Thin BFF: stance, check-in, chat, tiles, voice, reset
└── tests/
    ├── contract/                 # WorkIQProvider contract; agent/turn; voice contracts
    ├── integration/              # session-close→commitment→follow-up; stance switch; no-data
    └── unit/                     # stance composition; eval checks; provider mock

frontend/
├── src/
│   ├── pages/                    # Landing/stance picker; week check-in; coach; tiles
│   ├── components/               # StancePicker, MoodCheckin, ConversationTile, ChatPane, VoiceCall
│   └── services/                 # BFF client
└── tests/
```

**Structure Decision**: Web application (frontend + thin backend). The BFF holds all Foundry
credentials/identity and is the only component that talks to Foundry. The single coaching
agent lives behind `backend/src/agent/coach_agent.py`; **there is exactly one agent
configuration** and stance/mood/capability/voice are all inputs to it — protecting Principle
V at the code-structure level.

## Phase 0 — Research (`research.md`)

Resolve the open questions from the design doc before design:

1. **Memory model in Foundry Agent Service** — native persistent threads vs. external store;
   how to map a demo user to a durable thread; how to reset. Decision + rationale.
2. **Voice Live integration** — session lifecycle for role-play→debrief with one agent
   identity; how short-turn / one-question / tolerate-silence / graceful-interruption map to
   Voice Live controls; how voice writes back to the same thread.
3. **Stance prompt architecture** — base + stance + mood + (voice) layering; how proactive
   stance-shift suggestions are triggered without breaking the thread.
4. **Quality evaluation** — lightweight, transcript-based heuristics for Q:S ratio,
   bare-metric detection, suggestion counting, two-questions-before-advice, one-commitment,
   next-session follow-up. Decide heuristic definitions (e.g. suggestion markers list).
5. **Public-sector posture** — confirm no-real-data path, secret handling via Foundry-managed
   identity/env, and data residency/retention notes for a future real deployment.

**Output**: `research.md` with a Decision / Rationale / Alternatives entry per item; no
`NEEDS CLARIFICATION` left open (resolve via Assumptions consistent with the constitution).

## Phase 1 — Design (`data-model.md`, `contracts/`, `quickstart.md`)

**Data model** (`data-model.md`) — entities from the spec:

- `CoachAgent` (one config), `Stance` (enum + prompt fragment), `Mood` (Overloaded/Balanced/
  Isolated), `UserCoachingMemory`/`Thread`, `Commitment`, `WeekProfile`, `ConversationHook`.
- Relationships: one memory/thread per user; one standing commitment per user; week profile
  attaches as turn context; tile → hook → coach context.

**Contracts** (`contracts/`):

- `workiq-provider` — `getWeekProfile(userId) -> WeekProfile | null` (the swap boundary).
- `coach-turn` — request (userId, stance, mood, message, optional hook context) → response
  (assistant turn) with the constitutional invariants the eval harness checks.
- `session` — start, end-session (→ commitment), reset-memory.
- `voice-live` — start role-play, end role-play→debrief, persist to same thread.

**Quickstart** (`quickstart.md`): how to run the BFF + UI locally against Foundry with the
mock provider, set required env vars (no secrets in repo), seed a demo user, run the eval
harness, and reset memory between demos.

**Agent context update**: run the bundled agent-context update so the Copilot agent file
reflects this stack.

**Post-design Constitution re-check**: confirm the single-agent boundary, provider boundary,
and eval coverage still hold; update the table above if design changed anything.

## Implementation strategy (for later `/speckit.tasks`)

Sequenced so each step is independently demonstrable (mirrors prioritised user stories):

1. **Provider boundary + mock fixture** (VI) — `WorkIQProvider`, `MockWorkIQProvider`,
   `week_profile.json`, contract test, graceful no-data.
2. **Single CoachAgent + stance/mood prompt composition** (V, I–III) — one agent config; base
   + stance + mood prompt layers; bare-metric and question rules encoded.
3. **Text chat loop end to end** (US1, US2) — BFF chat endpoint; reflect-as-questions; stance
   switch mid-thread.
4. **Session close + persistent memory + follow-up** (US3, IV) — end-session flow, commitment
   persistence, next-session follow-up, reset-memory, per-user isolation.
5. **Conversation-hook tiles** (US4) — 3–4 tiles incl. briefing-as-hook; tapping pre-loads
   coach context.
6. **Voice Live role-play / conversation-prep** (US5) — counterpart role-play → coach debrief
   on the same agent/thread; short turns, one question, tolerate silence, graceful interrupt.
7. **Transcript-evaluation harness** (quality gates) — automate the constitutional checks over
   demo transcripts; wire into tests.

**Out of scope (roadmap, do not build now)**: networking summaries page, career-path guidance
page. When raised in conversation, the agent acknowledges them as future same-agent context.

## Risks & mitigations

- **Voice latency / interruption** feels unnatural → prototype Voice Live earliest after the
  text loop; tune turn length and interruption handling.
- **Memory persistence** semantics differ from expectation → settle in Phase 0; keep a thin
  local mapping so the demo is robust even if native threading is limited.
- **Quality rules unenforceable by prompt alone** → the eval harness is a first-class
  deliverable, not an afterthought.
- **Architecture drift** toward multiple agents → single agent factory + an architecture test
  asserting one agent identity across text and voice.

## Complexity Tracking

> No constitution violations to justify. Table intentionally empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|--------------------------------------|
| — | — | — |
