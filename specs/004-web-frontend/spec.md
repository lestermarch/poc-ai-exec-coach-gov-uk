# Feature Specification: Web Frontend (GOV.UK Design System) (POC)

**Feature Branch**: `004-web-frontend`

**Created**: 2026-06-24

**Status**: Draft

**Input**: User description: "GDS Design System web frontend for the Executive Coaching agent: landing stance picker, week check-in, coach chat window with example prompts, Voice Live call interface, and navigation to an exec dashboard that surfaces Work-IQ signals as conversation hooks (not static readouts), all WCAG 2.2 AA accessible"

## Overview

A web frontend for the Executive Coaching agent, conforming to the **GOV.UK Design System** and
**WCAG 2.2 AA**, talking to the existing FastAPI backend (003). It delivers the POC app flow: a
landing **stance picker**, a **week check-in**, a **coach chat** surface with example prompts, a
**Voice Live** call interface, and navigation to an **exec dashboard** that surfaces the (mocked)
Work-IQ week profile **as conversation hooks** — never as a static metric readout.

Feature boundaries: **001** = product behaviour; **002** = platform; **003** = the live agent +
APIs; **004** = the user-facing web app.

> **Constitutional anchor**: Reflection over reporting (Principle I). The dashboard MUST NOT be a
> BI-style readout. Each signal is presented as a reflective question / hook that opens the coach
> pre-loaded with that signal. Numbers are de-emphasised; the question is the point.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Choose how the coach shows up, then talk (Priority: P1)

A senior civil servant lands on the app, chooses "How should I show up today?" (Challenge me / Just
listen / Help me think / Steady me), gives a quick week check-in, and reaches a coach chat where
they can type or pick an example prompt and get coached.

**Why this priority**: This is the core journey — stance + mood + chat. With only this, there is a
usable, demonstrable coaching app.

**Independent Test**: Load the app, pick a stance, set a week mood, open the coach, send a message
(or an example prompt), and see a coach reply rendered accessibly.

**Acceptance Scenarios**:

1. **Given** the landing page, **When** the user selects a "show up" option, **Then** the chosen
   stance is carried into the session.
2. **Given** the week check-in, **When** the user selects Overloaded/Balanced/Isolated, **Then**
   the mood is carried into the session.
3. **Given** the coach chat, **When** the user sends a message or selects an example prompt, **Then**
   the reply from `/api/coach/turn` is appended to the conversation and announced to assistive tech.
4. **Given** a conversation, **When** the user ends the session, **Then** the captured commitment is
   shown.

---

### User Story 2 - A dashboard that starts conversations, not readouts (Priority: P1)

From the coach, the user navigates to an exec dashboard. It shows 3–4 signal **hooks** (meetings,
focus blocks, time balance, briefing). Each is phrased as a reflective prompt; tapping it opens the
coach pre-loaded with that signal as context — there is no bare-metric screen.

**Why this priority**: This is the product's signature inversion and a hard constitutional rule; it
must be visibly correct in the UI.

**Independent Test**: Open the dashboard; confirm each tile reads as a question/hook with the number
de-emphasised; activate a tile and confirm the coach opens with that signal as context.

**Acceptance Scenarios**:

1. **Given** the dashboard, **When** it renders, **Then** each signal appears as a reflective
   prompt/hook (not a standalone metric), with the underlying number de-emphasised.
2. **Given** a hook, **When** the user activates it, **Then** the coach opens with that signal as
   the opening context (`opened_hook`) and a reflective question.
3. **Given** the dashboard, **When** inspected, **Then** there is no page that presents the week
   profile purely as a table/chart of numbers.

---

### User Story 3 - Rehearse out loud (Voice Live) (Priority: P2)

The user starts a voice call to rehearse a difficult conversation: a clear start/stop control, a
live status, and a transcript — accessible and controllable.

**Why this priority**: The flagship added modality; the text journey (US1/US2) is the MVP.

**Independent Test**: Open the voice interface, request a session plan from
`/api/voice/roleplay/plan`, start/stop the call, and see status + transcript updates announced
accessibly.

**Acceptance Scenarios**:

1. **Given** the voice interface, **When** the user starts a call, **Then** a session plan is
   obtained and the call status is shown and announced (aria-live).
2. **Given** an active call, **When** the user stops it, **Then** the call ends and focus returns to
   a sensible control.
3. **Given** the call UI, **When** used with a keyboard/screen reader, **Then** all controls are
   operable and state changes are announced.

---

### User Story 4 - Accessible, GOV.UK-consistent throughout (Priority: P1)

Every page uses GOV.UK Design System components and meets WCAG 2.2 AA, including keyboard operation,
focus management for dynamic content, and aria-live announcements for chat/voice updates.

**Why this priority**: Public-sector accessibility is a baseline obligation, not a nice-to-have.

**Independent Test**: Keyboard-only and screen-reader pass over each page; automated a11y checks
pass; GOV.UK components/markup used throughout.

**Acceptance Scenarios**:

1. **Given** any page, **When** navigated by keyboard only, **Then** all interactive elements are
   reachable and operable with a visible focus indicator.
2. **Given** new chat/voice content, **When** it appears, **Then** it is announced via an
   appropriate aria-live region and focus is managed sensibly.
3. **Given** the pages, **When** checked, **Then** they use GOV.UK Design System components and pass
   automated accessibility checks with no serious violations.

---

### Edge Cases

- **Backend unavailable / error**: show a GOV.UK-styled error state; never lose the user's typed
  message.
- **No Work-IQ signals**: the dashboard still presents reflective hooks ("what should we pay
  attention to this week?") without inventing numbers.
- **Long coach replies / latency**: a visible, announced "coach is thinking" status.
- **Voice unsupported / mic denied**: a graceful fallback message; text chat remains available.
- **Returning user with a prior commitment**: surfaced as a follow-up at session start.
- **Reduced motion / high contrast / 400% zoom**: layout and content remain usable.

## Requirements *(mandatory)*

### Functional Requirements

**Journey & pages**

- **FR-001**: The app MUST provide a landing page with a stance picker labelled "How should I show
  up today?" offering Challenge me / Just listen / Help me think / Steady me.
- **FR-002**: The app MUST provide a week check-in (Overloaded / Balanced / Isolated) that sets the
  session mood.
- **FR-003**: The app MUST provide a coach chat surface that sends turns to `/api/coach/turn` and
  renders replies, including a small set of **example prompts** the user can select.
- **FR-004**: The app MUST allow ending a session (`/api/session/end`) and display the captured
  commitment, and surface any prior commitment as a follow-up at session start.
- **FR-005**: The app MUST provide navigation between coach, dashboard, and check-in using a GOV.UK
  navigation pattern.

**Dashboard as conversation hooks (constitutional)**

- **FR-006**: The dashboard MUST present 3–4 signal hooks (meetings, focus blocks, time balance,
  briefing) where each is a reflective prompt that opens the coach pre-loaded with that signal
  (`opened_hook`), NOT a static readout.
- **FR-007**: The dashboard MUST de-emphasise raw numbers; no page may present the week profile
  purely as a metrics table/chart.
- **FR-008**: When no signals are available, hooks MUST still render as reflective prompts without
  invented numbers.

**Voice**

- **FR-009**: The app MUST provide a Voice Live call interface that obtains a session plan from
  `/api/voice/roleplay/plan`, offers start/stop controls, and shows call status + transcript.
- **FR-010**: Voice controls and status MUST be keyboard-operable and announced to assistive tech;
  if voice is unavailable, the app MUST degrade to text chat with a clear message.

**Design system & accessibility**

- **FR-011**: The app MUST use the GOV.UK Design System (components, styles, layout) throughout.
- **FR-012**: The app MUST meet WCAG 2.2 AA, including visible focus, focus management for dynamic
  content, aria-live for chat/voice updates, target sizes, and operability at 400% zoom / reflow.
- **FR-013**: The app MUST use plain-English, GOV.UK content-style language.

**Integration & data**

- **FR-014**: The frontend MUST talk only to the existing backend BFF; it MUST NOT call Foundry or
  hold any keys/secrets.
- **FR-015**: A demo user identity is used; no real personal/tenant data is displayed; Work-IQ is
  the mocked week profile surfaced via the backend.

### Key Entities *(include if feature involves data)*

- **Stance choice** (the "show up" affordance) and **Mood** (week check-in) — session inputs.
- **Conversation** — the chat message list (user + coach turns) for the session.
- **Signal hook (tile)** — meetings / focus / time-balance / briefing entry point that opens the
  coach with that signal.
- **Commitment** — shown at session close and as a follow-up at next start.
- **Voice session plan** — instructions/voice/turn-detection config for the call.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can complete the core journey (stance → check-in → chat reply) without
  assistance.
- **SC-002**: 100% of dashboard tiles are conversation hooks (open the coach); zero pages present
  the week profile as a bare metrics readout.
- **SC-003**: All pages use GOV.UK Design System components and pass automated accessibility checks
  with no serious/critical violations.
- **SC-004**: The full app is operable by keyboard only and with a screen reader; dynamic chat/voice
  updates are announced.
- **SC-005**: A Voice Live call can be started and stopped from the UI, with status announced; text
  chat remains available if voice is unsupported.
- **SC-006**: No keys/secrets in the frontend; it talks only to the backend BFF.

## Assumptions

- A single demo user is sufficient; auth is minimal for the POC.
- The frontend follows the GOV.UK Design System even though this is an internal-facing tool, because
  the client is a UK government department and wants GDS consistency (the plan notes where coaching
  UX diverges from typical transactional GOV.UK patterns).
- The backend (003) is running and reachable; the frontend is a thin client over its endpoints.
- Full browser audio uses the Voice Live WebSocket per the plan returned by the backend; where audio
  cannot run in the demo environment, the text journey remains the MVP.
