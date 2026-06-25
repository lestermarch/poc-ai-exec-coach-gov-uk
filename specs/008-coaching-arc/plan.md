# 008 — Implementation plan

## Approach
Two largely independent slices that ship together:

- **A. IA refresh** (low risk, mostly templates): one Coach surface with a text/voice toggle, nav
  6 → 4, reciprocal callouts, copy fixes.
- **B. Coaching arc** (the substance): a prompt-driven arc (no server state machine), a best-effort
  phase read for the UI, constitution v1.2.0, and phase-aware eval gates.

The coaching behaviour is **purely prompt-driven**: the model reads the conversation signals and
self-selects its move. We do **not** build a server-side phase state machine — we only *infer* a phase
label (best-effort, like the existing emerging-themes feature) to show in the UI. A wrong label is
cosmetic and never affects a turn.

## Phase 1 — Constitution (governance first)
- `.specify/memory/constitution.md`: Principle II → "Coaching over prescription" (permit reflection,
  option generation, trade-off discussion, collaborative sense-making; still forbid telling the user
  what to do, premature action plans, productivity-assistant behaviour). Principle III: add a
  one-line phase-aware carve-out for the rare advisory turn. Bump 1.1.0 → **1.2.0** + Sync Impact
  Report. Principles I, IV untouched.

## Phase 2 — Coaching arc (backend prompts)
- `prompts/arc.md`: the Explore/Co-create/Act table, the signal indicators, the
  Reflect→Co-create→Recommend moves, and the guardrail. Co-create is the centrepiece.
- `prompts/base.md`: evolve rule 2 wording to match the constitution ("prescription" + co-create).
- `agent/stance.py`: `compose_system_prompt` layers `arc.md` for every stance (after base, before
  stance — so stance still colours how the arc is delivered).
- Unit: assert the arc layer appears in the composed prompt for all four stances.

## Phase 3 — Phase inference for the UI
- `agent/coach_agent.py`: `infer_phase(session_id) -> "explore"|"focus"|"act"` — one cheap,
  best-effort LLM call over the transcript (mirrors `extract_themes`; returns "explore" on any
  failure/empty). EchoLLMClient returns a deterministic phase for offline/tests.
- Combine with themes to avoid an extra round trip: extend the insight path so one call/endpoint
  returns `{ themes, phase }`. Endpoint: keep `GET /api/sessions/{id}/themes` but add `phase`
  (or add `infer` that returns both). Frontend `/coach/themes` proxy forwards `phase`.

## Phase 4 — Phase-aware eval
- `eval/transcript_checks.py`: turns may carry a `phase` tag (`explore|focus|act`). `EARLY_ADVICE`
  only fires in `explore`; the question-ratio gate relaxes its threshold in `act` (still > 0). Keep
  defaults backwards-compatible (absent phase ⇒ today's strict behaviour). Add tests.

## Phase 5 — Frontend IA (single Coach + toggle + nav)
- `layouts/base.njk`: nav → `Coach · My week · Past sessions · Commitments`; the **Coach** item is
  active for both `/coach` and `/voice`. Remove **Check in** and **Practise out loud**.
- A shared **mode toggle** partial (Text | Voice) rendered on both `/coach` and `/voice`, marking the
  current mode (accessible, no-JS friendly — two links styled as a toggle, `aria-current`).
- Reciprocal callouts: coach page → "Prefer to talk? Switch to voice"; voice page already has the
  reverse (keep, reworded). Remove the standalone "Practise out loud" CTA wording.
- `routes/`: ensure `currentPage` marks Coach active on `/voice`; keep `/check-in` reachable (entry
  flow) but off the nav.

## Phase 6 — Phase indicator UI
- Side panel on the coach page: a small **"Where we are"** chip — Exploring / Focusing / Ready to act
  — driven by the `phase` from the insight fetch (`chat.js`), updated with the same debounce as
  themes. `aria-live="polite"`, grey govuk-tag styling, never colour-only.

## Phase 7 — Test, deploy, PR
- `python -m pytest` (backend), `npm run build` (frontend), local end-to-end smoke of a maturing
  conversation + nav + toggle + phase.
- Rebuild both images (`az acr build --no-logs`), roll new Container Apps revisions, verify live.
- Push `008-coaching-arc`; open a PR (plain descriptive title — no "Phase X").

## Risks / mitigations
- **Over-correction into advice** → guardrail in `arc.md` + phase-aware `EARLY_ADVICE`; co-create
  stays question-rich.
- **Wrong phase label** → best-effort only; cosmetic; never blocks a turn.
- **Extra model call for phase** → fold into the existing themes call (one call, non-blocking, 2.5s
  debounce — no added turn latency).
- **Toggle no-JS** → implemented as links, not JS state.
