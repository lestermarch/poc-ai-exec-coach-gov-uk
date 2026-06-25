# 007 — Voice Live browser call (role-play → debrief)

**Status:** Implemented. **Builds on:** 003 (coaching agent + Voice Live adapter), 004 (frontend),
005 (Container Apps hosting). **Constitution:** voice is a *transport*, not a second coach
(Principle V); voice turn rules — short turns, one question at a time, tolerate silence, graceful
barge-in.

## Problem
The app offered text chat only. A `/voice` page existed but was unreachable (not in the nav) and its
browser call was a stub — it fetched a session *plan* then stopped at a `TODO`; no audio ever
streamed. Users could not actually *call* the coach.

## Goal
Let a senior leader **talk to the coach in the browser** for the primary Voice Live flow —
role-play / conversation preparation: the agent plays a counterpart, then drops back into coach to
debrief. Same coaching policy as text (stance + mood + Work-IQ grounding); only the transport differs.

## Decisions
- **Keyless relay topology.** The browser cannot reach the internal-only backend, and (keyless) it
  cannot hold the managed identity. So the public frontend **relays** the audio stream:
  `Browser ⇄ Frontend WS (/voice/stream) ⇄ Backend WS (/api/voice/stream) ⇄ Azure Voice Live (gpt-realtime, MI)`.
  The backend holds the identity and reuses the existing Python `azure-ai-voicelive` SDK session.
- **System prompt stays server-side.** The relay injects only stance/mood (from the express session)
  into the first frame; the coaching instructions are composed in the backend and never reach the
  client.
- **Server VAD** drives turn-taking (no push-to-talk); barge-in flushes browser playback.
- **Audio**: PCM16 mono 24 kHz both ways; browser captures via `getUserMedia` + ScriptProcessor,
  downsamples, base64-encodes; assistant audio deltas (SDK decodes to bytes) are re-base64-encoded
  for JSON transport and played via the Web Audio API.
- **Safety**: existing max-session (10 min) / idle (60 s) limits; explicit End.

## Scope
**In:** one Voice Live flow (role-play → debrief); reachable nav entry ("Practise out loud") + a coach
CTA; counterpart + objective inputs; live transcript; barge-in; phase switch button.
**Out (unchanged):** multi-flow voice, avatars, telephony, storing audio. No real Work-IQ data.

## Components
- `backend/src/voice/bridge.py` — transport-agnostic browser↔Voice Live bridge (unit-tested with fakes).
- `backend/src/api/app.py` — `@app.websocket("/api/voice/stream")` adapts Starlette WS to the bridge.
- `backend/Dockerfile` — adds the `voice` extra + `uvicorn[standard]` (WebSocket support).
- `frontend/app/voice-relay.js` + `server.js` — `ws` relay attached to the HTTP server.
- `frontend/assets/js/modules/voice.js` — mic capture, WS, PCM playback, barge-in, transcript.
- `frontend/app/views/voice.njk`, `layouts/base.njk`, `coach.njk` — UI + surfacing.

## Verification
- Unit: `tests/unit/test_voice_bridge.py` (frame protocol, debrief switch, no-endpoint guard).
- Live (proven): `scripts/voice_smoke.py` (keyless connect + model reply), `scripts/voice_ws_smoke.py`
  (backend WS accepts the full audio session config live), `scripts/voice_relay_smoke.py`
  (browser→relay→backend→Azure `ready` end-to-end).
- Manual (needs a mic): open `/voice`, Start, speak, confirm the coach replies in audio + transcript,
  interrupt to test barge-in, "Move to coach debrief", End.

## Assumptions
- The deployed managed identity holds `Cognitive Services User` on the Foundry account (it does).
- Browser audio (mic permission, Web Audio playback) is standard and not headless-verifiable; covered
  by the manual steps above.
