# Implementation Plan: Web Frontend (GOV.UK Design System) (004)

**Branch**: `004-web-frontend` | **Date**: 2026-06-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/004-web-frontend/spec.md`

## Summary

A server-rendered **Express + Nunjucks** web app using the official **`govuk-frontend`** package,
with small vanilla progressive-enhancement JS for the chat and voice. It delivers the POC journey:
landing **stance picker** → **week check-in** → **coach chat** (with example prompts) → optional
**Voice Live** call, plus `govukServiceNavigation` to an **exec dashboard** that surfaces the mocked
Work-IQ week profile **as conversation hooks** (question dominant, number de-emphasised, opens the
coach with `opened_hook`). The frontend talks only to the existing FastAPI backend (003); it holds
no keys. WCAG 2.2 AA throughout. Stack + component decisions and citations are in
[research.md](./research.md).

## Technical Context

**Language/Version**: Node.js 20+ (verified on 24); Express 4; Nunjucks 3; `govuk-frontend` 5;
vanilla JS (ES modules); Sass build via Vite or dart-sass.

**Primary Dependencies**: `express`, `nunjucks`, `govuk-frontend`, `express-session`; dev: `sass`/
`vite`, `nodemon`, `@axe-core/cli` (or `pa11y`) for automated a11y checks.

**Storage**: server-side `express-session` for the demo user's stance/mood/session_id (functional
cookie; no cookie banner). No database.

**Testing**: automated accessibility checks (axe/pa11y) on each page; manual keyboard + screen-
reader pass; a smoke check that the pages render and the backend client wraps the 003 endpoints.

**Target Platform**: modern browsers; the app runs as a small Node service in front of the FastAPI
backend.

**Project Type**: Web frontend (server-rendered) over the existing BFF.

**Constraints**: GOV.UK Design System components throughout; WCAG 2.2 AA; no keys/secrets in the
frontend or page source; talks only to the backend; dashboard tiles are hooks, never readouts
(Constitution I); never auto-change the user's stance (surface a notification — WCAG 3.2.2).

**Scale/Scope**: one demo user; 5 pages (landing, check-in, coach, dashboard, voice).

## Constitution Check

| # | Principle | Compliance |
|---|-----------|------------|
| I | Reflection over reporting | Dashboard hooks: question dominant, number in `govuk-hint`; no metrics-only page (FR-006/007). |
| II/III | Coaching/questions | UI renders the backend's question-led replies; example prompts are questions; stance-shift surfaced, not forced. |
| IV | Behaviour change | Commitment shown at session end + follow-up at start (FR-004). |
| V | One agent, many stances | Stance/mood are session inputs to the one backend agent; UI never implies multiple agents. |
| VI | Provider boundary | Frontend shows only the backend's surfaced signals (mocked Work-IQ); no direct data access. |
| VII | Data stewardship | No keys/secrets in the frontend; talks only to the BFF; demo user; privacy-notice link (FR-014/015). |

**Result**: PASS.

## Project Structure (repository root)

```text
frontend/
├── package.json, .nvmrc, vite.config.js (Sass + asset pipeline)
├── app/
│   ├── server.js                 # Express entry; static assets; Nunjucks (+ node_modules path)
│   ├── config.js                 # API base URL + session secret from env
│   ├── routes/                   # index (landing), check-in, coach (+ /coach/turn), dashboard, voice
│   ├── views/                    # base.njk layout + landing/check-in/coach/dashboard/voice.njk
│   └── middleware/               # session.js; api-client.js (thin wrapper over the 003 endpoints)
├── assets/
│   ├── scss/application.scss     # @use "govuk-frontend/dist/govuk"; @use components/*
│   │   └── components/_chat.scss, _hooks.scss, _voice.scss  (govuk tokens only)
│   └── js/application.js (initAll) + modules/chat.js, voice.js, prompt-buttons.js
└── README.md
```

**Structure Decision**: A new top-level `frontend/` (server-rendered Node app), separate from the
Python `backend/`. The `api-client` middleware is the only place that calls the FastAPI BFF.

## Phase 1 — Deliverables

1. **Scaffold**: `frontend/` Node app; install `govuk-frontend` + Express + Nunjucks; Sass build;
   serve govuk assets; base layout (`govukServiceNavigation` + `govukPhaseBanner` + footer privacy
   link; no Crown header).
2. **Journey pages**: landing (`govukRadios` stance), check-in (`govukRadios` mood), coach (chat
   list + `govukTextarea` + example prompt buttons), dashboard (hooks `<ul>`), voice (status +
   start/stop + transcript).
3. **API client middleware**: wrap `/api/session/start|end|reset`, `/api/coach/turn`,
   `/api/voice/roleplay/plan`; server-side session holds stance/mood/session_id.
4. **Progressive-enhancement JS**: chat (intercept submit → POST turn → append to `role="log"`),
   prompt-buttons (populate textarea), voice (fetch plan → WebSocket → transcript), all with the
   accessibility rules from research D3. No-JS fallback works (full page POST).
5. **Dashboard hooks**: server reads the mocked week profile via the backend and renders reflective
   prompts; activating a hook opens the coach with `opened_hook`.
6. **Accessibility + verification**: axe/pa11y on each page; keyboard/SR pass; SCSS uses govuk
   tokens only.

## Implementation strategy (for `/speckit.tasks`)

1. Scaffold + base layout + nav + Sass/govuk wiring (renders an accessible shell).
2. Landing + check-in (radios) + session start.
3. Coach chat (no-JS POST first, then JS enhancement + example prompts).
4. Dashboard hooks → coach with `opened_hook`.
5. Voice interface (plan fetch + status/transcript; WebSocket where audio available).
6. Stance-shift notification banner; commitment + follow-up display.
7. Accessibility checks + README + run against the backend.

## Risks & mitigations

- **GDS divergence (chat/voice not native)** → build from GDS primitives exactly per research D2/D3.
- **Secrets in page source (voice instructions)** → fetch plan server-side; keep system prompt out
  of the page; frontend holds no keys.
- **Accessibility regressions in dynamic content** → aria-live regions + no focus-jump on new
  messages + automated axe checks.
- **Auto-changing stance** → surface a `govukNotificationBanner`; require explicit user action.

## Complexity Tracking

> No constitution violations. Table intentionally empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|--------------------------------------|
| — | — | — |
