# 008 — Tasks

Ordered, dependency-aware. `[P]` = parallelisable with siblings.

## Constitution
- [ ] T001 Evolve Principle II → "Coaching over prescription" in `.specify/memory/constitution.md`;
  add the light phase-aware carve-out to Principle III; leave I & IV unchanged.
- [ ] T002 Bump constitution 1.1.0 → 1.2.0; update the Sync Impact Report and footer.

## Backend — coaching arc
- [ ] T003 Add `backend/src/agent/prompts/arc.md` (Explore/Co-create/Act, signals, moves, guardrail).
- [ ] T004 Evolve rule 2 in `backend/src/agent/prompts/base.md` to "coaching over prescription" + co-create.
- [ ] T005 Layer `arc.md` in `compose_system_prompt` (every stance) in `backend/src/agent/stance.py`.
- [ ] T006 [P] Unit: arc layer present in composed prompt for all four stances + voice.

## Backend — phase inference
- [ ] T007 `infer_phase(session_id)` in `coach_agent.py` (best-effort, one call, returns explore on
  failure); EchoLLMClient returns a deterministic phase for the "PHASE" prompt.
- [ ] T008 Return `phase` alongside `themes` (one call) on `GET /api/sessions/{id}/themes` in
  `backend/src/api/app.py`.
- [ ] T009 [P] Unit: phase endpoint returns a valid phase; echo path deterministic.

## Backend — phase-aware eval
- [ ] T010 `transcript_checks.py`: honour an optional per-turn `phase`; `EARLY_ADVICE` only in
  `explore`; relax the question-ratio gate in `act` (still > 0); defaults unchanged.
- [ ] T011 [P] Tests for phase-aware gates (explore vs act) + existing tests still green.

## Frontend — IA
- [ ] T012 `layouts/base.njk`: nav → `Coach · My week · Past sessions · Commitments`; Coach active on
  `/coach` and `/voice`; remove Check in + Practise out loud.
- [ ] T013 Shared mode-toggle partial (Text | Voice), `aria-current`, no-JS links; render on both pages.
- [ ] T014 Reciprocal callouts; remove practise/practice wording from nav/CTAs (page nouns may keep
  "practice").
- [ ] T015 Mark `currentPage='coach'` on the voice route so the Coach tab highlights.

## Frontend — phase indicator
- [ ] T016 `chat.js`: read `phase` from the insight fetch; render a "Where we are" govuk-tag
  (Exploring/Focusing/Ready to act) in the side panel, `aria-live="polite"`, debounced like themes.
- [ ] T017 `coach.njk`: add the phase chip container in the side panel (hidden until first update).

## Verify / ship
- [ ] T018 `python -m pytest` green; `npm run build` clean.
- [ ] T019 Local end-to-end smoke: maturing conversation advances phase + co-creates options; nav 4
  tabs; toggle round-trips text↔voice.
- [ ] T020 Rebuild both images; roll new Container Apps revisions; verify live.
- [ ] T021 Push `008-coaching-arc`; open PR (plain descriptive title).
