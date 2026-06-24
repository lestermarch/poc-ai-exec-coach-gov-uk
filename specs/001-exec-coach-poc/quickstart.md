# Quickstart — Executive Coaching Agent (POC)

How to run the POC locally against Microsoft Foundry with the mocked Work-IQ provider, seed a
demo user, run the coaching-quality eval harness, and reset memory between demonstrations.

> **No real Work-IQ/tenant data and no secrets in the repo** (Constitution VII). Signals come
> only from the local fixture; Foundry credentials come from the environment / managed
> identity.

## Prerequisites

- Python 3.12+
- Node 20+ (for the frontend)
- Access to a Microsoft Foundry project with **Agent Service** and **Voice Live** enabled
- Foundry endpoint + auth available via environment (or managed identity)

## 1. Configure environment (no secrets committed)

Copy the example file and fill in your values locally (`.env` is git-ignored):

```bash
cp .env.example .env
```

`.env.example` documents the required variables, e.g.:

```dotenv
FOUNDRY_PROJECT_ENDPOINT=
FOUNDRY_AGENT_MODEL=gpt-4o
FOUNDRY_VOICE_LIVE_ENDPOINT=
# Auth via Azure managed identity / az login is preferred; avoid static keys.
WORKIQ_PROVIDER=mock          # 'mock' for the demo; 'workiq' later
DEMO_USER_ID=demo-user-1
```

## 2. Backend

```bash
cd backend
python -m venv .venv && . .venv/Scripts/activate   # PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest                          # run unit + contract + integration tests (incl. eval harness)
uvicorn src.api.app:app --reload
```

The backend is a thin BFF; it is the only component that talks to Foundry and holds
credentials. The single coaching agent lives behind `backend/src/agent/coach_agent.py`.

## 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open the dev URL. Flow: **landing / stance picker** → **week check-in** → **coach** (text)
with **conversation-hook tiles** → optional **Voice Live** role-play.

## 4. Seed a demo user & mock signals

- The mock week profile lives at `backend/src/signals/fixtures/week_profile.json`. Edit it to
  shape the demo narrative (e.g. high `meeting_count`, low `focus_blocks_60min_plus`).
- The demo user id is `DEMO_USER_ID`. First run creates the user's persistent thread.

## 5. Demo a behaviour-change loop (Principle IV)

1. Start a session, pick a stance, set the week mood.
2. Coach reflects signals back as questions (never bare metrics).
3. End the session → exactly one commitment is captured and persisted.
4. Start a new session as the same user → the coach opens by following up on that commitment.

## 6. Run the coaching-quality eval harness

```bash
cd backend
pytest tests/ -k eval -q
```

The harness checks the constitutional gates on demo transcripts: no bare metric, Q:S ratio ≥
1.0, non-exempt turns contain a question, ≤1 suggestion/turn, no advice before two questions,
one commitment per completed session, and next-session follow-up.

## 7. Reset memory between demos

```bash
curl -X POST http://localhost:8000/api/session/reset -H "Content-Type: application/json" \
  -d '{"user_id":"demo-user-1"}'
```

Wipes the demo user's thread, mapping, and standing commitment (FR-016a).

## 8. Swap the Work-IQ provider later (SC-006)

Set `WORKIQ_PROVIDER=workiq` and provide a real implementation of the `WorkIQProvider`
Protocol (`backend/src/signals/provider.py`). No agent or UI changes are required.
