# Phase 0 Research — Web Frontend (GOV.UK Design System) (004)

**Feature**: `004-web-frontend` | **Date**: 2026-06-24

Grounded by the GOV.UK Design System Expert (consulting the gds-components / gds-styles /
gds-patterns / gds-implementation / gds-accessibility skills) against
design-system.service.gov.uk and frontend.design-system.service.gov.uk.

---

## D1. Stack — `govuk-frontend` + Express + Nunjucks + progressive-enhancement JS

**Decision**: Server-rendered **Express + Nunjucks** using the official **`govuk-frontend`** npm
package, with small **vanilla JS** modules layered on per page (chat, voice, prompt buttons).

**Rationale**: full Nunjucks macro support for GOV.UK components; progressive enhancement (HTML
first, JS as enhancement) is the most robust WCAG baseline; real API calls to the FastAPI backend
without SPA/CORS complexity; POC velocity. **Rejected**: `govuk-react` (unofficial, lags, not GDS-
endorsed); the GOV.UK Prototype Kit (for research prototypes with fake data, not real endpoints);
a React SPA (more complex to make WCAG-correct). This **supersedes** the advisory "Vite + React"
note in 001's design doc.

> Source: design-system.service.gov.uk (component docs); frontend.design-system.service.gov.uk.

## D2. Component map (canonical GDS)

| Feature | GDS component / pattern |
|---|---|
| Stance picker / mood check-in | `govukRadios` in a `fieldset` with `legend` (one-of-N question) |
| Chat message list | Custom `<ol role="log" aria-live="polite" aria-atomic="false">` (no native chat component) |
| Chat input | `govukTextarea` + `govukButton` (`data-prevent-double-click`) |
| Example prompts | `govukButton--secondary` `type="button"` (actions, not links) |
| Dashboard hooks | Custom `<ul>` with `govukLink` (the question, dominant) + `govuk-hint` (de-emphasised number) |
| Navigation | `govukServiceNavigation` (horizontal; no sidebar at POC scale) |
| Voice status | `<div role="status" aria-live="polite" aria-atomic="true">` + `govuk-inset-text` |
| Voice start/stop | `govukButton` / `govukButton--warning`; toggle `hidden`+`aria-hidden` together |
| Voice transcript | Custom `<ol role="log">` |
| Stance-shift suggestion | `govukNotificationBanner` (never auto-change the user's stance — WCAG 3.2.2) |

**Dashboard-as-hooks (constitutional)**: the question is the `govukLink` text (dominant, first in
DOM, largest); the number sits in `govuk-hint` (secondary colour, after the question). The link
carries `?hook=<key>` so the server opens the coach with `opened_hook` — works without JS. NOT
task-list (implies tasks), NOT summary-list (implies the user's own form data), NOT cards (no
official GDS card component).

## D3. Accessibility (WCAG 2.2 AA) must-dos

- **4.1.3 Status messages**: all dynamic status (new message, call connecting, stance-shift) in an
  `aria-live` region; never visual-only.
- **2.4.3 Focus order**: do NOT move focus to a new chat message — `role="log"`/`polite` announces
  it; leave focus on the textarea. Move focus only on full view changes (e.g. call start → End
  button).
- **2.4.7 Focus visible**: never `outline:none`; keep GOV.UK focus styles.
- **1.4.1 Use of colour**: coach vs user distinguished by a visually-hidden sender label, not
  colour alone.
- **2.5.8 Target size**: ≥24px targets; pad hook links (≥`govuk-spacing(2)`).
- **2.4.11 Focus not obscured**: nav must not fully cover a focused element.
- **1.4.4 Resize text / reflow**: `min-height` not fixed `height`; spacing tokens not px.
- **Streaming**: flush to the log at sentence boundaries, not character-by-character.
- Stance/mood are `govukRadios` (fieldset+legend); no custom toggle-tile component.

## D4. Conventions & gotchas

- **Internal tool, not service.gov.uk**: use `govukServiceNavigation` with the department/service
  name; omit the Crown/GOV.UK header unless genuinely on `*.service.gov.uk`. Include a
  `govukPhaseBanner` ("Alpha").
- **No cookie banner** for a functional server-side session; add a privacy-notice link in the
  footer (Consistent Help, 3.2.6 — same position every page).
- **Secrets**: the Voice Live `instructions`/`config` system prompt must not be exposed in page
  source/JS; the Express server proxies the plan and (ideally) the WebSocket. Frontend holds no keys.
- **Focus on view transitions**: full page loads reset focus to top naturally — do not add SPA-style
  focus management.

## Open items

1. Voice WebSocket: proxy through Express vs short-lived token — for the POC, fetch the plan
   server-side and keep system instructions out of the page; full audio is browser-side.
2. Sass build: Vite (or dart-sass CLI) compiling `application.scss` (`@use "govuk-frontend/dist/govuk"`).
