# Frontend — Executive Coaching Agent (GOV.UK Design System)

A server-rendered **Express + Nunjucks** web app using the official **`govuk-frontend`** package,
with small progressive-enhancement JS for the chat and voice. It is a thin client over the FastAPI
backend (003) — it holds **no keys** and talks only to the backend BFF. Built to the GOV.UK Design
System and WCAG 2.2 AA.

## Pages

| Route | Page | GDS pattern |
|-------|------|-------------|
| `/` | Landing — "How should I show up today?" | `govukRadios` (fieldset/legend) |
| `/check-in` | Week check-in (mood) | `govukRadios` |
| `/coach` | Coach chat + example prompts + end/commitment | `<ol role="log">`, `govukTextarea`, `govukButton--secondary` |
| `/dashboard` | "My week" — conversation **hooks** (not readouts) | `<ul>` with `govukLink` (question) + `govuk-hint` (de-emphasised number) |
| `/voice` | Voice Live role-play | `role="status"`, `govukButton` / `govukButton--warning`, `<ol role="log">` |

Navigation: `govukServiceNavigation` (internal departmental tool — no Crown header; `Alpha` phase
banner). The dashboard tiles are **conversation hooks**: the question dominates and the signal
number sits in de-emphasised `govuk-hint` text; selecting one opens the coach with that signal
(`opened_hook`) — never a bare-metric readout (Constitution: reflection over reporting).

## Run it

```bash
# 1. Start the backend (from ../backend) — offline echo or live Foundry both work:
cd ../backend && python -m uvicorn api.app:app --app-dir src --port 8000

# 2. Install + build + run the frontend:
cd ../frontend
npm install
npm run build          # compiles Sass -> public/css, bundles JS -> public/js
API_BASE_URL=http://localhost:8000 npm start   # http://localhost:3000
# or: npm run dev   (build + nodemon)
```

The frontend works whether the backend runs offline (`EchoLLMClient`) or against live Foundry — it
is backend-agnostic.

## Architecture

```
Browser  <-->  Express (Nunjucks + govuk-frontend, progressive-enhancement JS)
                     <-->  FastAPI backend BFF (003)  -->  Foundry
```

- `app/middleware/api-client.js` — the only place that calls the backend.
- `app/stances.js` — maps the "show up" affordances (Challenge me / Just listen / Help me think /
  Steady me) to the backend stance enum.
- Voice: the route proxies `/api/voice/roleplay/plan`; the coaching **system instructions stay
  server-side** (not exposed in page source). Full browser audio opens the Voice Live WebSocket
  client-side using the returned plan.
- Every page works **without JavaScript** (full-page POST); JS enhances chat (live region append)
  and voice.

## Accessibility (WCAG 2.2 AA)

Built to the GOV.UK Design System with the accessibility rules grounded in
`specs/004-web-frontend/research.md`: `main` landmark, radios as fieldset/legend, chat/voice updates
in `aria-live` regions, no focus-jump on new messages, focus moved to the End button on call start,
`govukButton--warning` for End, visually-hidden sender labels (not colour alone), kept GOV.UK focus
styles, ≥24px targets.

Automated check (needs a ChromeDriver matching your local Chrome):

```bash
npm run a11y   # @axe-core/cli over the pages
```

> Note: the landing page passes axe with only the standard "region" best-practice note on
> `.govuk-phase-banner` — an inherent artefact of the canonical GOV.UK phase-banner placement in
> `beforeContent` (a moderate best-practice rule, not a WCAG A/AA serious/critical violation).

## What's stubbed

Full duplex **browser audio** for Voice Live (mic capture + playback over the WebSocket) is marked
TODO in `assets/js/modules/voice.js` — the accessible session lifecycle, status, transcript, and the
server-side plan proxy are in place; wiring the audio stream is environment-specific.
