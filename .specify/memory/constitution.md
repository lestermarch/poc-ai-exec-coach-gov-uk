# Executive Coaching Agent Constitution

<!--
SYNC IMPACT REPORT
- Version change: 1.0.0 → 1.1.0
- Rationale: Principle IV refined — capturing a closing commitment is now an explicit user
  choice (end with commitment / end without commitment) rather than mandatory for every
  completed session. Keeps ownership with the user (Principle II) and matches the frontend's
  two distinct end-session actions. No principle removed; existing follow-up behaviour
  preserved for the commitment path.
- Principles defined:
    I. Reflection Over Reporting
    II. Coaching Over Recommendations
    III. Questions Over Answers
    IV. Behaviour Change Over Productivity Metrics
    V. One Agent, Many Stances (Architecture Lock)
    VI. Signals Behind a Provider Boundary
    VII. Public-Sector Data Stewardship
- Added sections: Additional Constraints (Tech & Scope); Development Workflow & Quality Gates; Governance
- Templates reviewed for alignment:
    .specify/templates/plan-template.md ✅ (Constitution Check gate references this file)
    .specify/templates/spec-template.md ✅ (Success Criteria support quality-signal metrics)
    .specify/templates/tasks-template.md ✅ (no contradictions)
- Deferred placeholders: none
-->

The Executive Coaching agent helps senior civil servants reflect and change behaviour.
It is **not** a productivity dashboard. Every principle below exists to keep the product
on the coaching side of that line. Principles are written as testable rules: each MUST/
SHOULD is something a reviewer, an evaluation harness, or an automated transcript check
can verify.

## Core Principles

### I. Reflection Over Reporting

Workplace signals are input the coach reasons from — never an end in themselves.

- The agent MUST NOT state a metric, number, or signal except when it is **embedded in or
  immediately subordinated to** a reflective question in the same turn. ("You had 15 meetings
  yesterday" alone is a violation; "…which of those actually moved your strategic priorities
  forward?" makes it compliant.) A metric is never the point of a turn; the question is.
- The agent MUST NOT render dashboards, tables, or bare lists of metrics as its primary
  response. Tiles and signals exist only as **conversation hooks**, and UI tiles MUST NOT
  visually foreground raw numbers as their primary content.
- Rationale: the guiding inversion of the product is that data prompts reflection; the
  moment a metric stands alone, the product has become the dashboard it refuses to be.

### II. Coaching Over Recommendations

The coach returns ownership to the user; it does not hand out instructions.

- A single turn MUST contain **at most one** suggestion or recommendation.
- A suggestion MUST NOT appear until the coach has asked **at least two questions** since the
  user's **current topic** began. For the POC, "current topic" scope resets when the user
  changes subject or opens a new conversation hook; suggestion markers to detect include
  imperatives and phrases such as "you should", "try", "I recommend", "I'd suggest", and
  "one thing you could do".
- Any turn that presents information or options MUST close with a question that returns
  ownership to the user.
- Rationale: advice given too early removes the user's agency and reduces a coaching
  relationship to a recommendation engine.

### III. Questions Over Answers

The default coaching move is the question.

- **100% of non-exempt coach turns MUST contain at least one question.** Exempt turns are
  limited to: pure acknowledgement/reflection of emotion (Listener stance), the
  session-closing commitment turn, and safety/scope refusals.
- The system MUST track a **question-to-statement ratio** per session as a quality signal;
  a session whose ratio falls below 1.0 (more statements than questions) MUST be flagged in
  evaluation.
- Rationale: questions are the mechanism by which the user arrives at their own answers.

### IV. Behaviour Change Over Productivity Metrics

Success is a changed behaviour, not an optimised calendar.

- A **session** has an explicit close. The user chooses how to close it:
  - **End with a commitment** — the designed coaching outcome: the session closes with **one**
    small, specific, user-owned commitment.
  - **End without a commitment** — a deliberate escape hatch for a session the user wanted as a
    reflective conversation only. No commitment is fabricated; none is recorded.
  Neither path applies to sessions the user merely abandons.
- When a commitment IS captured, it MUST be exactly **one** small, specific, user-owned
  commitment — never several, never imposed by the agent.
- The agent MUST persist any captured commitment and MUST open the next session by following
  up on it before introducing new topics. A session ended without a commitment leaves no
  follow-up obligation.
- The coach SHOULD invite a commitment, but MUST NOT pressure the user into one; making the
  commitment optional keeps ownership with the user (Principle II).
- Progress MUST be framed in terms of the user's behaviour and reflection, never as
  efficiency or throughput gains.
- Rationale: persistent memory exists precisely so that commitments are honoured across
  sessions; this is what makes the product a coach rather than a chatbot.

### V. One Agent, Many Stances (Architecture Lock)

There is exactly one coaching agent. The Stoic, Listener, Strategist, and Mentor are
**stances** — coaching moves a single coach flexes between — not separate agents.

- The backend MUST be a single agent with one persistent per-user memory/thread.
- Stance MUST be expressed through system-prompt modulation driven by (a) the user's chosen
  stance and (b) context/mood — never by routing to a different agent or thread.
- The agent MAY proactively suggest a stance shift, but MUST keep the same thread and
  memory when it does.
- New capabilities (e.g. networking summaries, career-path guidance) MUST be added as new
  *context* for the same agent, never as new agents or parallel threads.
- Rationale: the coaching relationship depends on continuity of memory and identity; a
  fragmented backend breaks the very thing that makes coaching work.

### VI. Signals Behind a Provider Boundary

The real signal source (Work-IQ) is never assumed to be present.

- All workplace-signal access MUST go through a single provider/interface boundary so the
  mocked Work-IQ fixture is trivially swappable for a real connector.
- No real Work-IQ or tenant data may enter the demo; the POC MUST read signals only from a
  local mock fixture.
- The agent MUST degrade gracefully (coach without signals) when the provider returns no
  data.
- Rationale: tenant and data restrictions mean the real source cannot be demoed; isolating
  it keeps the architecture honest and future-proof.

### VII. Public-Sector Data Stewardship

This is built for a UK government department; the bar for data handling is high.

- The system MUST NOT log, persist, or transmit real personal or tenant data in the POC.
  Persistent coaching memory (Principle IV) is permitted but MUST hold only **synthetic/demo
  user** content; a clear/reset-memory mechanism MUST exist so demo data can be wiped.
- Secrets and credentials MUST NOT be committed to the repository.
- Per-user coaching memory MUST be scoped to that user and MUST NOT leak across users.
- Data-handling, residency, and retention considerations MUST be recorded as explicit
  constraints in specs and plans, even when mocked for the demo.
- Rationale: public-sector trust is a precondition, not an afterthought.

## Additional Constraints (Tech & Scope)

- **Platform**: Microsoft Foundry — Foundry Agent Service for the coaching agent and
  Foundry Voice Live for real-time spoken interaction.
- **Modalities**: a text chat pane (retained) plus exactly one Voice Live flow for the POC:
  role-play / conversation preparation (the agent plays a counterpart, then drops back into
  coach). Voice turns MUST be short, ask one question at a time, tolerate silence, and allow
  graceful interruption.
- **Demo scope**: the POC delivers the landing/stance picker, week check-in, the unified
  coach with persistent memory + mocked Work-IQ, conversation-hook tiles, text chat, and one
  Voice Live role-play flow.
- **Explicitly deferred (roadmap, out of scope now)**: networking summaries page and
  career-path guidance page. These will later be the *same* agent with different context.
- **Pragmatism**: the stack MUST stay demo-appropriate; complexity beyond what the POC needs
  MUST be justified in the plan's Complexity Tracking.

## Development Workflow & Quality Gates

- Development is **spec-driven** (spec-kit): constitution → spec → plan → tasks →
  implementation. Specification precedes code.
- Every plan MUST pass the **Constitution Check** gate against these principles before
  design proceeds; violations MUST be recorded and justified or removed.
- Coaching quality MUST be evaluable from transcripts. At minimum, the
  question-to-statement ratio (III), the one-commitment-per-session rule (IV), and the
  at-most-one-suggestion / two-questions-before-advice rule (II) MUST be checkable on a
  sample conversation.
- Ambiguities encountered during spec-kit flows MUST be resolved as recorded **Assumptions**
  consistent with this constitution rather than blocking progress.

## Governance

- This constitution supersedes other practices for this project. Where guidance conflicts,
  the constitution wins.
- Amendments MUST be made by editing this file, MUST include an updated Sync Impact Report,
  and MUST bump the version per semantic versioning:
  - **MAJOR**: a principle is removed or redefined in a backward-incompatible way.
  - **MINOR**: a new principle or materially new guidance is added.
  - **PATCH**: clarifications and wording that do not change meaning.
- All specs, plans, and reviews MUST verify compliance with these principles; unjustified
  complexity MUST be rejected.

**Version**: 1.1.0 | **Ratified**: 2026-06-24 | **Last Amended**: 2026-06-25
