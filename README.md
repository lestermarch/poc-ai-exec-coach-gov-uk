# AI Executive Coaching Agent (Proof of Concept)

An **Executive Coaching agent** for senior civil servants in a UK government
department, built on **Microsoft Foundry** (Foundry Agent Service + Voice Live).

This is a **proof of concept**. It is a coach, not a productivity dashboard: it
uses workplace signals (meetings, focus time, collaboration patterns) as *input
the coach reasons from*, surfaced only as **questions** — never as plain reports.

> Instead of *"you had 15 meetings yesterday"*, the coach asks:
> *"You had 15 meetings yesterday — which of those actually moved your strategic
> priorities forward?"*

## Core design

- **One coaching agent, multiple selectable stances** (not four separate agents).
  The four stances — **The Stoic**, **The Listener**, **The Strategist**, **The
  Mentor** — are coaching *moves* a single coach flexes between, modulated by the
  user's chosen stance and their context/mood.
- **Persistent per-user memory/thread** so each session can close with a small,
  specific commitment and the next session follows up on it.
- **Work-IQ as input** (mocked for the POC behind a provider interface) — a
  structured "week profile" the agent reasons from.
- **Two modalities:** a text chat pane and one **Voice Live** role-play /
  conversation-preparation flow.

## Spec-driven development

This repository is developed with [spec-kit](https://github.com/github/spec-kit)
targeting the **GitHub Copilot** agent.

| Artifact | Location |
| --- | --- |
| Constitution | `.specify/memory/constitution.md` |
| Design doc | `docs/design-doc.md` |
| Feature spec | `specs/` |
| Implementation plan | `specs/` |
| Infrastructure (Bicep) | `infra/` |

## Status

🚧 Bootstrapping. Constitution, design doc, spec, implementation plan, Phase 0/1 design docs,
and the task breakdown are in place. The **Foundry-independent backend core is implemented and
tested** (`backend/`, 38 passing tests): the Work-IQ provider boundary + mock, the single
coaching agent with stance/mood/voice prompt composition, per-user memory, the transcript
quality-eval harness, and an offline BFF (session/turn/end/reset) that demonstrates the
commitment→follow-up loop. Live Foundry wiring, Voice Live, and the web frontend are the
remaining work (see `specs/001-exec-coach-poc/tasks.md`).

## Constraints

Public-sector / UK government department context. **No real Work-IQ data** is
used in the demo; tenant and data-handling restrictions apply (see the design
doc and constitution).
