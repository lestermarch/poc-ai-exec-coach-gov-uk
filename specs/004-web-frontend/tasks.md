# Tasks: Web Frontend (GOV.UK Design System) (004)

**Input**: Design documents from `specs/004-web-frontend/`

**Prerequisites**: plan.md, spec.md, research.md

**Tests**: Verification is automated accessibility checks (axe/pa11y) per page + a render/smoke check
+ manual keyboard/SR pass. GDS components and WCAG 2.2 AA gate every page.

**Binding decisions** (research/plan): Express + Nunjucks + `govuk-frontend` + progressive-
enhancement JS; dashboard tiles are hooks (question dominant, number in `govuk-hint`); never
auto-change stance; no keys/secrets in the frontend.

## Format: `[ID] [P?] [Story] Description`

## Path Conventions

`frontend/app/`, `frontend/assets/` at repo root.

---

## Phase 1: Setup

- [ ] T001 Scaffold `frontend/` Node app: `package.json` (express, nunjucks, govuk-frontend, express-session; dev: sass/vite, nodemon, @axe-core/cli), `.nvmrc`.
- [ ] T002 Sass/asset pipeline: `assets/scss/application.scss` (`@use "govuk-frontend/dist/govuk"`); build to `public/`; serve govuk assets + compiled CSS/JS from Express.
- [ ] T003 [P] `app/application.js` runs govuk-frontend `initAll()`.

---

## Phase 2: Foundational (Blocking Prerequisites)

- [ ] T004 `app/server.js`: Express + Nunjucks configured with the `node_modules/govuk-frontend/dist` search path; static routes; view engine.
- [ ] T005 `app/config.js` + `app/middleware/session.js`: API base URL + session secret from env; server-side `express-session` holding `user_id`, `stance`, `mood`, `session_id`.
- [ ] T006 `app/middleware/api-client.js`: thin wrapper over the 003 endpoints (`session/start|end|reset`, `coach/turn`, `voice/roleplay/plan`); the only place that calls the BFF; no keys.
- [ ] T007 `app/views/layouts/base.njk`: `govukServiceNavigation` (Coach / My week / Check in; department service name, no Crown header), `govukPhaseBanner` ("Alpha"), footer with privacy-notice link; skip link; correct `<title>`/lang.

**Checkpoint**: An accessible GDS shell renders with working navigation.

---

## Phase 3: User Story 1 — Stance, check-in, chat (Priority: P1) 🎯 MVP

**Goal**: Land → pick "How should I show up today?" → week check-in → coach chat with replies and
example prompts.

**Independent Test**: Complete stance → mood → send a message/example prompt → see an announced
coach reply; keyboard-only operable.

- [ ] T008 [US1] `views/landing.njk` + `routes/index.js`: stance picker via `govukRadios` (fieldset/legend "How should I show up today?", 4 items with hints).
- [ ] T009 [US1] `views/check-in.njk` + `routes/check-in.js`: mood `govukRadios`; POST starts the session (`api-client.session_start`) and stores `session_id`; surface any prior commitment as a follow-up.
- [ ] T010 [US1] `views/coach.njk` + `routes/coach.js`: chat list `<ol role="log" aria-live="polite" aria-atomic="false">` with visually-hidden sender labels; `govukTextarea` + `govukButton` (`data-prevent-double-click`); no-JS full-page POST to `/coach/turn` works.
- [ ] T011 [P] [US1] Example prompts: `govukButton--secondary` `type="button"` with `data-prompt`; `assets/js/modules/prompt-buttons.js` populates the textarea.
- [ ] T012 [US1] `assets/js/modules/chat.js`: intercept submit → POST `/api/coach/turn` → append reply to the log at sentence boundaries; keep focus on the textarea; "coach is thinking" status in an aria-live region.
- [ ] T013 [P] [US1] `assets/scss/components/_chat.scss`: coach/user message styling with govuk colour tokens (never colour alone; square corners; `min-height`).
- [ ] T014 [US1] End session control → `session/end`; show the captured commitment (`govukPanel` or inset text).

**Checkpoint**: Core coaching journey works with and without JS.

---

## Phase 4: User Story 2 — Dashboard as conversation hooks (Priority: P1)

**Goal**: An exec dashboard of reflective hooks that open the coach pre-loaded — never a readout.

**Independent Test**: Each tile reads as a question with the number de-emphasised; activating it
opens the coach with `opened_hook`; no metrics-only page exists.

- [ ] T015 [US2] `views/dashboard.njk` + `routes/dashboard.js`: hooks `<ul>` with `govukLink` (the question, dominant) + `govuk-hint` (de-emphasised signal); 3–4 hooks (meetings, focus blocks, time balance, briefing); links carry `?hook=<key>`.
- [ ] T016 [US2] `routes/coach.js`: when `?hook=<key>` is present, open the coach with `opened_hook` so the first turn reflects that signal as a question; no-data path renders reflective prompts without numbers.
- [ ] T017 [P] [US2] `assets/scss/components/_hooks.scss`: hook list styling (left border via govuk tokens; ≥`govuk-spacing(2)` padding for target size); number visually secondary.

**Checkpoint**: US1 + US2 — full text MVP with the constitutional dashboard.

---

## Phase 5: User Story 3 — Voice Live call interface (Priority: P2)

**Goal**: Start/stop a spoken role-play with status + transcript, accessibly.

**Independent Test**: Start → plan fetched, status announced, focus to End; stop → ends, focus
returns; keyboard/SR operable; graceful fallback if voice unavailable.

- [ ] T018 [US3] `views/voice.njk` + `routes/voice.js`: status `<div role="status" aria-live="polite" aria-atomic="true">` + `govuk-inset-text`; `govukButton` start / `govukButton--warning` end (toggle `hidden`+`aria-hidden`); transcript `<ol role="log">`; route proxies `voice/roleplay/plan` (system instructions stay server-side).
- [ ] T019 [US3] `assets/js/modules/voice.js`: fetch plan → open Voice Live WebSocket → inject transcript lines; manage focus (to End on start, back on stop); mic-denied/unsupported fallback message; cleanup on stop/disconnect.
- [ ] T020 [P] [US3] `assets/scss/components/_voice.scss`: transcript styling (govuk tokens).

**Checkpoint**: All journeys functional.

---

## Phase 6: Polish & Cross-Cutting

- [ ] T021 [US1] Stance-shift: when `suggested_stance_shift` is returned, render a `govukNotificationBanner` offering to switch (explicit consent; never auto-change — WCAG 3.2.2).
- [ ] T022 [P] Error states: backend-unavailable / latency handled with GOV.UK-styled messages; the user's typed message is never lost.
- [ ] T023 [P] Accessibility verification: run axe/pa11y on every page; fix serious/critical issues; manual keyboard + screen-reader pass; confirm focus rules (no focus-jump on new message; focus visible kept).
- [ ] T024 `frontend/README.md`: how to install, build Sass, run against the backend, and run the a11y checks; note the GDS conventions (no Crown header, Alpha phase banner, no cookie banner).

---

## Dependencies & Execution Order

- Setup (T001–T003) → Foundational (T004–T007) → US1 (T008–T014) → US2 (T015–T017) → US3
  (T018–T020) → Polish (T021–T024).
- US2 builds on US1's coach route; US3 is independent of US2 once Foundational is done.

## Parallel opportunities

- T003; T011/T013 within US1; T017; T020; T022/T023 are `[P]`.

## Implementation Strategy

MVP = Setup + Foundational + US1 + US2 (accessible GDS coaching app with the conversation-hook
dashboard). Then US3 Voice Live, then polish + a11y verification. Build each page no-JS-first, then
enhance — the most robust WCAG path.

## Notes

- GOV.UK components throughout; WCAG 2.2 AA gates each page.
- Dashboard tiles are hooks, never readouts (Constitution I).
- Frontend holds no keys; talks only to the backend BFF; voice system prompt stays server-side.
- Never auto-change the user's stance.
