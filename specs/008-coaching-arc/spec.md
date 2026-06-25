# 008 — Coaching arc (Explore → Co-create → Act) + IA refresh

**Status:** Specified. **Builds on:** 001 (stance/prompt composition, eval harness), 003 (live
agent), 004 (frontend), 006 (memory). **Constitution:** evolves Principle II (→ v1.2.0).

## Problem (from customer feedback)
1. **Copy** — "Practise" reads as a typo (it's correct British English, but the perception is bad).
2. **Navigation** — six top-level tabs feel confusing; two of them ("Coach" text, "Practise out
   loud" voice) are the *same* agent in different modalities, which fragments the experience.
3. **Coaching feel** — the coach can feel *too reflective* and never quite gets practical.

The real gap (agreed with the customer) is **not** "be more solution-focused" — it is a **stronger
transition from reflection into option generation**. A conversation that ends with clearer thinking,
a small set of *surfaced* options, and an owned commitment feels practical *and* coach-like. Jumping
straight from reflection to recommendation makes it feel like "a better Copilot, not a coach."

## Goal
Introduce a deliberate **coaching arc — Explore → Co-create → Act** — whose **centrepiece is the
Co-create move**, and tidy the information architecture so the product reads as **one coach** with a
text/voice toggle.

## Decisions
- **One coach, two modalities.** Fold the separate voice tab into a single **Coach** surface with an
  accessible **text / voice toggle**. This also removes the practise/practice wording from the nav.
- **Nav: 6 → 4 tabs** — `Coach · My week · Past sessions · Commitments`. Remove **Check in** from the
  persistent nav (it is a session-start step); the **Coach** tab is active for both text and voice.
- **Reciprocal modality callouts** — each modality points to the other.
- **A new coaching *move*, not a 5th stance.** `Reflect → Co-create → Recommend` is a progression
  every stance flexes through (the Strategist reaches Co-create faster; the Listener lingers in
  Explore). It is **not** added to the "How should I show up?" picker.
- **Phase detection by signals, not turn counts.** The model self-assesses the phase each turn from
  conversational signals (below); phases may **regress** when new information appears.
- **Surface the phase in the UI** (Exploring / Focusing / Ready to act) so the progression is felt.
- **Constitution v1.2.0** — Principle II "Coaching over recommendations" → **"Coaching over
  prescription"**; Principle III gains a light phase-aware carve-out for the rare advisory turn;
  Principles I and IV unchanged.

## The arc

| Phase | Signals (model infers) | Coaching move |
|-------|------------------------|---------------|
| **Explore** | ambiguity high; user still unpacking; new information appearing | **Reflect** — "What makes this difficult?" |
| **Focus / Co-create** *(centrepiece)* | problem becoming clearer; recurring themes; user begins asking "what should I do?" | **Co-create** — "Let's think through three approaches together — advantages and risks of each? Which resonates?" |
| **Act** | user asks for options; conversation stabilising on one challenge; readiness to move | **Advise sparingly** then commit — "One option worth considering is… how does that sit with you?" |

**Guardrail (the customer's own warning, made mechanical):** do not over-correct into a recommendation
engine. Co-create only when Focus signals are genuinely present; advisory only sparingly in Act. The
existing `EARLY_ADVICE` protection is kept but becomes phase-aware. Co-create stays **question-rich**
(options always close by handing a choice back), so Principle III mostly holds.

## Scope
**In:** the arc as a prompt layer; signal-based phase self-assessment; a best-effort phase read for the
UI (reusing the themes-style mechanism); the phase indicator; the single-Coach text/voice toggle; nav
reduction to 4; reciprocal callouts; constitution v1.2.0; phase-aware eval gates; copy fixes.
**Out / unchanged:** the four stances and the picker; persistent memory; voice transport (007); real
Work-IQ data; auth. No new Azure resources.

## Components
- `backend/src/agent/prompts/arc.md` — new layer (phases, signals, moves, guardrail). Layered in
  `compose_system_prompt` for **every** stance.
- `backend/src/agent/prompts/base.md` — evolve rule 2 to "coaching over prescription" + co-create.
- `backend/src/agent/coach_agent.py` — best-effort `infer_phase` (one cheap call, like themes);
  returned alongside themes for the UI.
- `backend/src/api/app.py` — phase exposed on the themes/insight endpoint.
- `backend/src/eval/transcript_checks.py` — phase-aware `EARLY_ADVICE` / question-ratio gates.
- `.specify/memory/constitution.md` — v1.2.0.
- `frontend/app/views/layouts/base.njk` — 4-tab nav; Coach active for `/coach` + `/voice`.
- `frontend/app/views/coach.njk`, `voice.njk` — text/voice toggle + reciprocal callouts; phase chip.
- `frontend/assets/js/modules/chat.js` — render the phase indicator from the insight fetch.

## Verification
- Unit: phase-aware eval tests; arc layer present in composed prompt for all stances.
- Live: drive a multi-turn conversation that matures Explore→Focus→Act and confirm the coach
  co-creates options (not bare advice) and the phase indicator advances; nav shows 4 tabs; the
  text/voice toggle round-trips.
- Backend suite green; frontend builds; deploy to Azure and verify before the PR.

## Assumptions
- "4 tabs down from 6" = remove Voice Coach (folded into Coach) + Check in; sessions and commitments
  stay separate.
- Phase is a best-effort UI signal; the *coaching* adapts purely from the prompt (no hard
  server-side state machine), so a wrong phase label never breaks a turn.
