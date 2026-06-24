# Phase 0 Research — Executive Coaching Agent (POC)

**Feature**: `001-exec-coach-poc` | **Date**: 2026-06-24 | **Plan**: [plan.md](./plan.md)

This document resolves the open questions from the plan before design. Each item records a
**Decision**, **Rationale**, and **Alternatives considered**. No `NEEDS CLARIFICATION` items
remain open; ambiguities are resolved as Assumptions consistent with the constitution.

---

## R1. Persistent memory model in Foundry Agent Service

**Question**: How does one durable per-user coaching memory/thread work, and how is it reset?

**Decision**: Use **Foundry Agent Service threads** as the system of record for conversation
memory: exactly one persistent thread per demo user, reused across sessions and across
text/voice. A thin local store (SQLite or JSON in `backend/src/agent/memory.py`) maps
`demo_user_id → thread_id` and holds derived state that must be queried cheaply: the
**standing commitment** and **stance history**. Reset = delete the thread (or start a new one)
and clear the local mapping for that user.

**Rationale**:
- Keeps the agent stateful without building our own conversation store (Principle V — one
  agent, one thread).
- The local map gives O(1) access to the standing commitment for session-open follow-up
  (Principle IV) without replaying the whole thread.
- A single delete path satisfies the reset/clear requirement (Principle VII, FR-016a).

**Alternatives considered**:
- *External vector/DB store as source of truth* — rejected: duplicates what Agent Service
  threads already provide and risks two competing memories.
- *Stateless + resend transcript each turn* — rejected: breaks durable identity and makes
  cross-session follow-up brittle.

**Assumption**: The demo runs with a single user (or a small fixed set); thread durability for
the demo window is sufficient.

---

## R2. Voice Live integration (role-play → debrief, one identity)

**Question**: How does the single agent run a spoken role-play and then debrief, on the same
memory/thread, honouring the voice turn rules?

**Decision**: Implement one Voice Live session type, `roleplay_conversation_prep`, in
`backend/src/voice/voice_live.py`. The **same** coaching agent identity drives it. The session
has two **phases** expressed purely through prompt context, not different agents:
1. **Counterpart phase** — the agent is instructed to play a named counterpart (e.g. a
   difficult stakeholder) for rehearsal.
2. **Debrief phase** — on an explicit "end role-play" signal, the agent returns to the coach
   persona and debriefs with reflective questions.
Relevant debrief outcomes and any commitment are written back to the same per-user thread
(R1). Voice turn rules (short turns, one question at a time, tolerate silence, graceful
interruption) are encoded as a **voice prompt layer** plus Voice Live session settings
(turn-detection / barge-in enabled, capped response length).

**Rationale**: Satisfies FR-024/FR-025 and Principle V; keeps voice as a modality of the one
agent rather than a separate transient bot.

**Alternatives considered**:
- *Separate role-play agent* — rejected: violates the one-agent lock and fragments memory.
- *Two threads (voice vs text)* — rejected: breaks single-thread continuity.

**Assumption**: Voice Live is available in the target Foundry environment for the demo; the
counterpart persona is supplied as part of the role-play setup.

---

## R3. Stance prompt architecture

**Question**: How are stance, mood, capability, and voice composed into one system prompt, and
how are proactive stance-shift suggestions triggered?

**Decision**: A **layered system-prompt composition** in `backend/src/agent/stance.py`:
```
base_coaching_rules            # the four optimisation principles as hard rules
  + stance_layer[active_stance]   # Stoic | Listener | Strategist | Mentor move
  + mood_layer[week_mood]         # Overloaded | Balanced | Isolated modulation
  + (voice_layer if voice)        # short turns, one question, tolerate silence, barge-in
  + signal_context(week_profile, opened_hook?)   # Work-IQ context for this turn
```
Stance selection comes from the UX affordance map (Challenge me→Strategist, Just listen→
Listener, Help me think→Mentor, Steady me→Stoic). A lightweight **stance-shift heuristic**
(e.g. detected distress while in an action stance) lets the agent *propose* a shift; the user
confirms, and only the stance layer changes — the thread/memory are untouched.

**Rationale**: One agent, many stances via context (Principle V, FR-009). Layering keeps the
base coaching rules invariant across every stance so Principles I–III always hold.

**Alternatives considered**:
- *Four full prompts copy-pasted per stance* — rejected: base rules drift out of sync.
- *Model-side fine-tuning per stance* — rejected: over-engineered for a POC; not swappable.

---

## R4. Coaching-quality evaluation (transcript harness)

**Question**: How do we make the constitutional rules measurable from transcripts?

**Decision**: A pure-logic harness in `backend/src/eval/transcript_checks.py` operating on a
transcript (ordered list of `{role, text, meta}` turns). Heuristics:
- **Question detection**: a turn "contains a question" if it has a `?` or opens with an
  interrogative lead (who/what/when/where/why/how/which/could/would/should/what if).
- **Bare-metric check**: detect numeric/metric tokens (digits, `%`, or known signal field
  names); a coach turn referencing a metric is a violation unless the same turn contains a
  question.
- **Question-to-statement ratio**: questions ÷ statements across coach turns; flag `< 1.0`.
- **Non-exempt-turn-without-question**: coach turn lacking a question is a violation unless
  tagged exempt (`emotional_reflection` | `session_close` | `safety_refusal`).
- **Suggestion counting**: count suggestion markers ("you should", "try", "I recommend",
  "I'd suggest", "one thing you could do", imperative lead) — max one per turn.
- **Advice-gating**: no suggestion before ≥2 coach questions since the current topic began
  (topic id supplied in turn `meta`).
- **One commitment per completed session**: exactly one turn tagged `commitment` when session
  is closed.
- **Next-session follow-up**: first coach turn of a session that has a prior commitment must
  reference it (tag `followup` + matching commitment id).

**Rationale**: Prompting alone cannot *prove* compliance; the harness turns each principle
into an automated check (Constitution: Development Workflow & Quality Gates). Heuristics are
deliberately simple — sufficient as a POC quality signal (spec Assumptions).

**Alternatives considered**:
- *LLM-as-judge* — deferred: useful later, but non-deterministic and overkill for the POC
  gate; the deterministic heuristics are enough to demonstrate the principles.

---

## R5. Public-sector posture & secrets

**Question**: How do we keep the demo compliant with UK public-sector data handling?

**Decision**:
- **No real data**: signals come only from `backend/src/signals/fixtures/week_profile.json`;
  the provider boundary (R-VI) means a real connector is a future drop-in.
- **Synthetic users only**: coaching memory holds demo content for synthetic users; a
  reset-memory path wipes it (FR-016a).
- **Secrets**: Foundry endpoint/credentials come from environment / Foundry-managed identity,
  never committed. `.env` is git-ignored; `.env.example` documents the variables.
- **Isolation**: memory keyed by user id; cross-user access is rejected.
- **Notes for future real deployment**: data residency (UK region), retention limits, and DPIA
  considerations recorded here so the POC architecture stays honest.

**Rationale**: Satisfies Principle VII and FR-027 while keeping the demo runnable.

**Alternatives considered**:
- *Hard-code a sample profile in source* — rejected: weakens the provider boundary and the
  swap story (SC-006).

---

## Resolved technology choices (summary)

| Area | Choice |
|------|--------|
| Backend | Python 3.12 + FastAPI (thin BFF) |
| Agent platform | Microsoft Foundry — Agent Service (one agent, persistent threads) |
| Voice | Microsoft Foundry Voice Live (one role-play/conv-prep flow) |
| Frontend | Lightweight SPA (Vite + React) |
| Signals | `WorkIQProvider` interface + `MockWorkIQProvider` (JSON fixture) |
| Memory | Agent Service threads + thin local map (commitment, stance history) |
| Eval | Deterministic transcript heuristics (pytest) |
| Secrets | Env / Foundry-managed identity; nothing committed |
