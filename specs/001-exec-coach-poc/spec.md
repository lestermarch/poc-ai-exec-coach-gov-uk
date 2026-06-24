# Feature Specification: Executive Coaching Agent (POC)

**Feature Branch**: `001-exec-coach-poc`

**Created**: 2026-06-24

**Status**: Draft

**Input**: User description: "Executive Coaching agent POC: single agent, multiple stances, mocked Work-IQ, text chat plus one Voice Live role-play flow"

## Overview

An executive coach for senior civil servants that helps them reflect and change behaviour.
It treats workplace signals as **input it reasons from**, surfaced **only as questions** —
never as plain reports. It is one coaching agent that flexes between four **stances**, keeps
a **persistent per-user memory**, and reads a **mocked Work-IQ** week profile as context.
The POC offers a text chat pane and one spoken role-play / conversation-preparation flow.

Normative rules for this feature live in `.specify/memory/constitution.md`. Product
rationale lives in `docs/design-doc.md`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reflect on my week as questions, not a report (Priority: P1)

A senior civil servant opens the app, chooses how the coach should show up today, gives a
quick read on their week, and is coached to reflect — the coach reasons from their workplace
signals but never just reports them; it turns every signal into a question.

**Why this priority**: This is the heart of the product — the inversion that makes it a
coach, not a dashboard. If only this works, there is still a viable, demonstrable MVP.

**Independent Test**: Launch the app, pick a stance, set a week mood, open the coach (with
the mock week profile loaded), and confirm the coach reflects signals back as questions and
never presents a bare metric.

**Acceptance Scenarios**:

1. **Given** a loaded mock week profile showing a high meeting count, **When** the user opens
   the coach, **Then** any reference to that signal is accompanied by a reflective question in
   the same turn (e.g. "…which of those actually moved your priorities forward?").
2. **Given** any coaching turn that mentions a metric, **When** the response is inspected,
   **Then** it does not present the metric as a standalone statement, table, or list.
3. **Given** a coaching conversation, **When** the turns are inspected, **Then** 100% of
   non-exempt turns contain at least one question and the question-to-statement ratio is at
   least 1.0.
4. **Given** the user asks directly for advice early on, **When** the coach responds, **Then**
   it provides at most one suggestion and only after at least two questions, and closes with a
   question that returns ownership to the user.

---

### User Story 2 - One coach, the stance I need today (Priority: P1)

The user selects how the coach should "show up" (Challenge me / Just listen / Help me think /
Steady me), and the same coach adapts its style accordingly; it may gently suggest a
different stance when the conversation calls for it — without losing the thread.

**Why this priority**: The single-agent, multi-stance model is the locked architectural
decision and a core demo message. It is independently demonstrable alongside US1.

**Independent Test**: Start a conversation in one stance, observe style; switch stance and
observe the style change within the same continuous conversation and memory.

**Acceptance Scenarios**:

1. **Given** the user picks "Just listen", **When** they share something emotional, **Then**
   the coach validates emotion before offering any action.
2. **Given** the user picks "Challenge me", **When** they describe a problem, **Then** the
   coach treats it as solvable and pushes toward action while still closing with a question.
3. **Given** an active conversation, **When** the user changes stance mid-session, **Then**
   the conversation, memory, and thread continue unbroken with a changed coaching style.
4. **Given** the user expresses distress while in an action-oriented stance, **When** the
   coach responds, **Then** it may propose shifting to a more validating stance while keeping
   the same thread.

---

### User Story 3 - Close the loop with a commitment, picked up next time (Priority: P1)

Each session ends with one small, specific commitment the user owns. When the user returns,
the coach follows up on that commitment before anything else — demonstrating that it
remembers and that the point is behaviour change, not metrics.

**Why this priority**: Persistent memory and follow-up are what make this coaching rather
than a one-off chatbot; it proves Principle IV. Essential to the demo narrative.

**Independent Test**: Complete a session so a commitment is recorded; start a new session as
the same user and confirm the coach opens by following up on the recorded commitment.

**Acceptance Scenarios**:

1. **Given** a session reaches an explicit close (user "end session" or coach-led wrap-up),
   **When** the coach closes, **Then** exactly one small, specific, user-owned commitment is
   captured and persisted.
2. **Given** a returning user with a prior commitment, **When** a new session starts, **Then**
   the coach follows up on that commitment before introducing new topics.
3. **Given** two different users, **When** each returns, **Then** neither sees the other's
   commitments or memory.

---

### User Story 4 - Tiles that start conversations, not readouts (Priority: P2)

The user sees 3–4 tiles (meetings, focus blocks, time balance, briefing). Each tile is a
**conversation hook**: tapping it opens the coach pre-loaded with that signal as context and
immediately turns it into a reflective question — never a static readout.

**Why this priority**: A strong demonstration of "reflection over reporting" in the UI, but
the core coaching loop (US1–US3) can be shown without it.

**Independent Test**: Tap each tile and confirm it opens the coach with that signal as
context and a reflective opening question, with no standalone metric screen.

**Acceptance Scenarios**:

1. **Given** the dashboard, **When** the user taps the "meetings" tile, **Then** the coach
   opens pre-loaded with the meetings signal and opens with a question about it.
2. **Given** any tile, **When** it is rendered, **Then** it acts as a hook (tappable into the
   coach) rather than a terminal readout of numbers.

---

### User Story 5 - Rehearse a hard conversation by voice (Priority: P2)

The user starts a spoken Voice Live call to prepare for a difficult conversation. The coach
plays the counterpart (e.g. a challenging stakeholder), then drops back into coach to debrief
— with short turns, one question at a time, tolerating silence and graceful interruption.

**Why this priority**: The flagship added modality for the POC. High demo value, but the text
experience (US1–US3) is the MVP and can stand alone.

**Independent Test**: Start the Voice Live flow, role-play a counterpart, end the role-play,
and confirm the coach debriefs by voice using short, single-question turns.

**Acceptance Scenarios**:

1. **Given** the user starts the role-play flow, **When** they speak, **Then** the agent
   responds in-character as the counterpart with short spoken turns.
2. **Given** the role-play ends, **When** the agent debriefs, **Then** it returns to the coach
   persona and asks reflective questions about how the rehearsal went.
3. **Given** a spoken exchange, **When** the user pauses or interrupts, **Then** the agent
   tolerates the silence and yields gracefully to interruption, asking one question at a time.

---

### Edge Cases

- **No signals available**: When the Work-IQ provider returns no data, the coach MUST still
  coach (degrade gracefully) without inventing metrics.
- **User resists every question**: The coach must avoid turning into a recommendation engine;
  it stays within the at-most-one-suggestion rule.
- **User shares acute distress or risk**: The coach validates first and stays within scope;
  it does not provide clinical or crisis advice and surfaces an appropriate boundary.
- **Out-of-scope requests** (e.g. networking summaries, career-path page): acknowledged as
  roadmap, not fulfilled as new features in the POC.
- **Empty / brand-new user with no prior commitment**: session opens without a follow-up but
  still closes with a new commitment.
- **Voice interruption mid-sentence**: the agent stops and listens rather than talking over.

## Requirements *(mandatory)*

### Functional Requirements

**Coaching behaviour (the core loop)**

- **FR-001**: The system MUST present a single coaching agent (not multiple agents) to the
  user across all stances and modalities.
- **FR-002**: The agent MUST NOT state any metric or signal except when it is embedded in or
  immediately subordinated to a reflective question in the same turn; the question, not the
  metric, MUST be the point of the turn.
- **FR-003**: The agent MUST NOT present metrics as standalone dashboards, tables, or bare
  lists as a primary response.
- **FR-004**: 100% of non-exempt coach turns MUST contain at least one question; the only
  exempt turns are pure emotional reflection (Listener), the session-closing commitment turn,
  and safety/scope refusals.
- **FR-005**: The agent MUST present at most one suggestion per turn, and only after at least
  two questions have been asked since the user's current topic began; "current topic" resets
  when the user changes subject or opens a new conversation hook. Any turn presenting
  information/options MUST close with a question that returns ownership to the user.
- **FR-006**: The system MUST compute and expose a per-session question-to-statement ratio as
  a quality signal, flagging sessions below 1.0.

**Stances**

- **FR-007**: Users MUST be able to choose how the coach "shows up" via four affordances:
  Challenge me (Strategist), Just listen (Listener), Help me think (Mentor), Steady me
  (Stoic).
- **FR-008**: The agent's style MUST modulate by stance: Stoic separates control from
  non-control; Listener validates emotion before action; Strategist pushes toward action;
  Mentor asks more than tells.
- **FR-009**: Stance MUST be modulated via system-prompt composition driven by the chosen
  stance and the week-mood, not by switching to a different agent or thread.
- **FR-010**: The agent MAY proactively suggest a stance shift, and MUST keep the same thread
  and memory when a shift occurs.

**Week check-in & mood**

- **FR-011**: Users MUST be able to set a week check-in of Overloaded / Balanced / Isolated.
- **FR-012**: The week check-in MUST feed mood into stance modulation.

**Memory & behaviour change**

- **FR-013**: The system MUST maintain one persistent memory/thread per user.
- **FR-014**: A session has an explicit close (a user-triggered "end session" action or a
  coach-led wrap-up). Each completed session MUST close with exactly one small, specific,
  user-owned commitment, which MUST be persisted.
- **FR-015**: On a returning user's next session, the agent MUST follow up on the prior
  commitment before introducing new topics.
- **FR-016**: A user's memory and commitments MUST be isolated to that user and MUST NOT leak
  across users.
- **FR-016a**: A clear/reset-memory mechanism MUST exist so that demo coaching memory can be
  wiped between demonstrations.

**Signals (Work-IQ provider)**

- **FR-017**: The system MUST read workplace signals through a single provider/interface
  boundary, with a mock implementation for the POC.
- **FR-018**: The mock provider MUST supply a "week profile" including at least: meeting_count,
  meeting_fragmentation, focus_blocks_60min_plus, time_balance, recurring_attendees,
  after_hours_load, accepted_vs_declined_ratio.
- **FR-019**: The provider boundary MUST be swappable for a real Work-IQ connector without
  changes to the agent or UI.
- **FR-020**: The agent MUST coach gracefully when the provider returns no data.

**Surfaces & tiles**

- **FR-021**: The app MUST present a landing/stance picker ("How should I show up today?").
- **FR-022**: The dashboard MUST present 3–4 tiles (meetings, focus blocks, time balance,
  briefing) where each tile is a conversation hook that opens the coach pre-loaded with that
  signal as context — not a static readout. The "briefing" tile MUST be a conversation hook
  derived from the same week profile (e.g. "what should we pay attention to this week?"), not
  a separate summary/report surface.

**Modalities**

- **FR-023**: The system MUST provide a text chat pane as a coaching surface.
- **FR-024**: The system MUST provide one Voice Live flow for the POC: role-play /
  conversation preparation, in which the agent plays a counterpart and then debriefs as coach.
  The voice flow MUST use the same single coaching agent identity and MUST persist relevant
  debrief context and any commitment to the same per-user memory/thread as the text surface.
- **FR-025**: Voice interactions MUST use short turns, ask one question at a time, tolerate
  silence, and allow graceful interruption.

**Scope & data**

- **FR-026**: Networking summaries and career-path guidance MUST be out of scope for the POC
  (roadmap), and any request for them MUST be acknowledged as future, same-agent capability.
- **FR-027**: The system MUST NOT use real Work-IQ or tenant data in the POC and MUST NOT
  commit secrets to the repository.

### Key Entities *(include if feature involves data)*

- **Coaching Agent**: the single agent persona; holds base coaching rules; renders all
  stances. One per product, not per stance.
- **Stance**: one of Stoic / Listener / Strategist / Mentor; a system-prompt modulation, not
  an agent. Surfaced as the "show up" affordances.
- **User Coaching Memory / Thread**: persistent, per-user record of reflections, stance
  history, and the standing commitment.
- **Commitment**: one small, specific, user-owned action captured at session close and
  followed up next session.
- **Week Profile (Work-IQ signal)**: structured weekly signal context (meeting_count,
  meeting_fragmentation, focus_blocks_60min_plus, time_balance, recurring_attendees,
  after_hours_load, accepted_vs_declined_ratio).
- **Week Check-in / Mood**: Overloaded / Balanced / Isolated, feeding stance modulation.
- **Conversation Hook (Tile)**: a meetings / focus / time-balance / briefing entry point that
  opens the coach with that signal as context.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a representative demo conversation, 100% of turns that reference a signal also
  contain a reflective question about it (zero bare-metric turns).
- **SC-002**: Across a demo session, the question-to-statement ratio is at least 1.0.
- **SC-003**: In any single turn, the agent makes at most one suggestion, and no suggestion
  appears before at least two questions have been asked on that topic.
- **SC-004**: 100% of completed sessions (user- or coach-initiated wrap-up) end with exactly
  one recorded commitment, and 100% of returning-user sessions open by following up on the
  prior commitment.
- **SC-005**: A user can change stance mid-conversation and continue in the same thread with no
  loss of memory, and the coaching style observably changes.
- **SC-006**: Swapping the mock Work-IQ provider for a different provider implementation
  requires no changes to agent or UI code (single-boundary change).
- **SC-007**: The Voice Live role-play flow completes end to end: counterpart role-play →
  coach debrief, using short single-question turns with tolerated silence and graceful
  interruption.
- **SC-008**: No real Work-IQ/tenant data and no secrets are present in the repository or demo.

## Assumptions

- A single demo user (or a small fixed set) is sufficient to demonstrate persistent memory.
- A lightweight web UI and a thin backend-for-frontend are acceptable for the demo.
- The mock week profile is representative enough to drive meaningful coaching.
- The question-to-statement ratio can be computed from transcripts with a simple heuristic for
  the POC (e.g. counting question marks / question-form turns), sufficient as a quality signal.
- "Stance" affordance labels map fixedly to stances (Challenge me→Strategist, Just listen→
  Listener, Help me think→Mentor, Steady me→Stoic), while the agent may still suggest shifts.
- Authentication is minimal for the POC; per-user isolation is demonstrated rather than
  hardened to production standards.
- A "session" is bounded by an explicit close (user "end session" action or coach-led
  wrap-up); abandoned sessions are not subject to the one-commitment rule.
- "Current topic" for the two-questions-before-advice rule is tracked with a lightweight
  heuristic (resets on user subject change or opening a new conversation hook).
- Voice Live is available in the target Foundry environment for the demo.
