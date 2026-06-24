# Design Doc — Executive Coaching Agent (POC)

**Status**: Draft for review
**Owner**: POC team
**Date**: 2026-06-24
**Platform**: Microsoft Foundry (Foundry Agent Service + Voice Live)
**Audience**: Senior civil servants in a UK government department

> This document captures the product thinking and architecture. The normative rules
> live in `.specify/memory/constitution.md`; the feature requirements live in
> `specs/001-exec-coach-poc/spec.md`; the build approach lives in
> `specs/001-exec-coach-poc/plan.md`.

---

## 1. Problem & product stance

Senior leaders are time-poor and over-measured. Tools that show them *more* dashboards
add to the noise. This product takes the opposite stance: it is an **executive coach**,
not a productivity dashboard.

The guiding inversion: workplace signals (meetings, focus time, collaboration patterns)
are **input the coach reasons from**, surfaced **only as questions** — never as plain
reports.

> Instead of "you had 15 meetings yesterday", it asks:
> "you had 15 meetings yesterday — which of those actually moved your strategic
> priorities forward?"

If we ever find ourselves rendering a metric without a question attached, we have drifted
back into being the dashboard we set out to replace (Constitution Principle I).

## 2. Goals & non-goals

**Goals (POC)**

- Demonstrate a credible executive coach that reflects signals back as questions.
- Prove the **single-agent, multi-stance** model end to end.
- Prove **persistent per-user memory** by closing each session with a commitment and
  following up next session.
- Prove the **Work-IQ provider abstraction** with a swappable mock.
- Demonstrate one **Voice Live** flow: role-play / conversation preparation.

**Non-goals (now; on the roadmap)**

- Networking summaries page.
- Career-path guidance page.
- Real Work-IQ / tenant data integration.
- Multi-tenant scale, production auth/SSO hardening, analytics at scale.

These deferred pages are explicitly **the same agent with different context** later — not
new agents and not new backends.

## 3. The core architecture decision (locked)

**One coaching agent with multiple selectable stances** — NOT four separate agents.

The four stances are coaching *moves* a single coach flexes between:

| Stance | Coaching move | Reframed UX affordance |
| --- | --- | --- |
| **The Stoic** | Separate what's in your control from what isn't | "Steady me" |
| **The Listener** | Validate emotion before suggesting action | "Just listen" |
| **The Strategist** | Treat problems as solvable; push toward action | "Challenge me" |
| **The Mentor** | Ask more than tell; help you arrive at your own answers | "Help me think" |

Why a single agent:

- **Continuity of memory and identity.** Coaching depends on a relationship; splitting the
  backend into four agents fragments memory and breaks follow-up on commitments.
- **Fluid stance shifts.** A real coach flexes mid-conversation. The agent MAY proactively
  suggest a stance shift while keeping the same thread.
- **Extensibility.** New capabilities arrive as new *context*, not new agents.

```mermaid
flowchart TD
    subgraph Frontend["Frontend (lightweight web UI)"]
        L["Landing - 'How should I show up today?'<br/>stance picker"]
        C["Week check-in<br/>Overloaded / Balanced / Isolated"]
        T["Conversation-hook tiles<br/>(meetings, focus, balance, briefing)"]
        Chat["Text chat pane"]
        Voice["Voice Live call<br/>(role-play / conv. prep)"]
    end

    subgraph Backend["Thin backend (BFF)"]
        Stance["Stance + mood → system-prompt modulation"]
        Mem["Persistent per-user memory / thread"]
        WIQ["Work-IQ provider interface"]
    end

    subgraph Foundry["Microsoft Foundry"]
        Agent["Foundry Agent Service<br/>ONE coaching agent"]
        VL["Voice Live"]
    end

    Mock[("Mock Work-IQ<br/>week-profile JSON")]

    L --> Stance
    C --> Stance
    T --> Chat
    Chat --> Stance
    Voice --> VL
    Stance --> Agent
    Mem --> Agent
    WIQ --> Agent
    WIQ --> Mock
    VL --> Agent
    Agent --> Chat
```

## 4. Optimisation principles (the backbone)

These are stated normatively in the constitution; summarised here as the product's spine:

1. **Reflection over reporting** — never state a metric without attaching a reflective
   question.
2. **Coaching over recommendations** — at most one suggestion per turn, and only after at
   least two questions; information/options always close with a question that returns
   ownership.
3. **Questions over answers** — almost every turn contains a question; we track a
   question-to-statement ratio as a quality signal.
4. **Behaviour change over productivity metrics** — each session closes with one small,
   specific commitment, and the next session follows up on it.

## 5. Capabilities (modes of the one agent)

All are mostly prompt + context driven on the single agent:

1. Scenario-based coaching
2. Role-play conversations
3. Feedback on difficult discussions
4. Strategic advice
5. Industry insight exploration
6. Conversation preparation
7. Executive-style mentoring and questioning

## 6. Modalities

- **Text chat pane** (retained). The primary surface.
- **Voice Live** (added). For the POC we prioritise **one** flow: **role-play /
  conversation preparation** — the agent plays a counterpart (e.g. a difficult stakeholder),
  then drops back into coach to debrief.

**Voice prompt rules**: short turns, one question at a time, tolerate silence, interrupt
gracefully. These map directly to the constitution's voice constraints.

## 7. Work-IQ as input (mocked for the POC)

Work-IQ is the real signal source but cannot be demoed due to tenant/data restrictions. For
the POC it is mocked as a small JSON fixture — a **week profile** — passed to the agent as
structured context.

Illustrative fields:

```json
{
  "meeting_count": 38,
  "meeting_fragmentation": 0.72,
  "focus_blocks_60min_plus": 2,
  "time_balance": { "meetings": 0.78, "focus": 0.14, "admin": 0.08 },
  "recurring_attendees": ["Stakeholder A", "Stakeholder B"],
  "after_hours_load": 0.31,
  "accepted_vs_declined_ratio": 0.93
}
```

**Provider boundary.** All signal access goes through one interface (e.g.
`WorkIQProvider.getWeekProfile(userId)`), with a `MockWorkIQProvider` reading the fixture.
Swapping in a real connector later is a one-class change — no agent or UI changes. The agent
must coach gracefully even when the provider returns nothing.

## 8. App flow (POC, pared back from the original mock-up)

1. **Landing → stance picker** — "How should I show up today?" (Challenge me / Just listen /
   Help me think / Steady me).
2. **Week check-in** — Overloaded / Balanced / Isolated → feeds **mood** into stance
   modulation.
3. **Unified coach** — single agent, persistent memory, mocked Work-IQ week profile as input.
4. **Dashboard reframed** — 3–4 tiles (meetings, focus blocks, time balance, briefing) where
   each tile is a **conversation hook** (tappable → opens the coach pre-loaded with that
   signal as context), **not** a static readout.
5. **Two interaction modes** — text chat pane (kept) + one Voice Live role-play / conv-prep
   flow.
6. **Deferred** — networking summaries page and career-path guidance page (roadmap; same
   agent, different context).

## 9. Stance system-prompt design

A single base coaching system prompt encodes the four optimisation principles. A **stance
layer** and a **mood layer** are composed on top per turn:

- **Base**: identity (executive coach, not dashboard), the four principles as hard rules,
  voice/turn rules when in voice.
- **Stance layer**: the active stance's move (e.g. Stoic → dichotomy of control; Listener →
  validate before advising).
- **Mood layer**: derived from the week check-in (Overloaded → steadier, fewer asks;
  Isolated → more connection-oriented questions).
- **Signal context**: the Work-IQ week profile and any tile the user tapped to open the
  coach.

The agent MAY recommend a stance shift (e.g. detecting distress → suggest Listener) while
preserving the thread and memory.

## 10. Persistent memory / thread per user

One durable thread per user holds the coaching relationship: prior reflections, the standing
commitment from last session, and stance history. Session open follows up on the prior
commitment before new topics; session close records exactly one new commitment. This is the
mechanism that makes behaviour change (Principle IV) real rather than aspirational.

## 11. Public-sector & data constraints

- No real Work-IQ or tenant data in the demo; signals come only from the mock fixture.
- No secrets in the repository; configuration via environment / Foundry-managed identity.
- Per-user memory is isolated per user and must not leak across users.
- Data residency, handling, and retention are recorded as explicit constraints even while
  mocked, to keep the design honest for a future real deployment.

## 12. Risks & open questions

- **Voice latency / interruption UX** in Voice Live for natural role-play — validate early.
- **Memory persistence model** in Foundry Agent Service (native threads vs. external store)
  — to be settled in the plan.
- **Quality evaluation**: how to compute the question-to-statement ratio and commitment
  checks from transcripts in a lightweight way for the POC.
- **Stance auto-shift**: how assertive the agent should be about suggesting a stance change
  without undermining user control.

## 13. Assumptions

- A lightweight web UI is acceptable for the demo front end.
- A thin backend-for-frontend mediates between UI and Foundry (keys/identity stay server-side).
- Single demo user (or a tiny set) is sufficient to show persistent memory.
- The mock week profile is representative enough to drive meaningful coaching.
