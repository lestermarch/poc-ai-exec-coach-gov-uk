# Quickstart — Coaching Agent (003): deploy, chat live, voice

Bring the single coaching agent to life on the Foundry platform (002): register the agent, run
live text chat grounded in Work-IQ, and stand up the Voice Live role-play session. Everything is
**keyless** (Entra tokens / managed identity).

## Prerequisites

- The 002 platform deployed (account, project, gpt-4o, gpt-realtime, managed identity).
- Python 3.12; `az login`.
- **Data-plane roles** on the Foundry account for whoever runs this:
  - app in deployment → the user-assigned managed identity already holds them (002).
  - local dev → grant **your** user the same roles (keyless, no keys):
    ```bash
    ACCT=$(az cognitiveservices account show -n <account> -g <rg> --query id -o tsv)
    ME=$(az ad signed-in-user show --query id -o tsv)
    az role assignment create --assignee-object-id $ME --assignee-principal-type User \
      --role 64702f94-c441-49e6-a78b-ef80e0188fee --scope $ACCT   # Foundry/Azure AI Developer
    az role assignment create --assignee-object-id $ME --assignee-principal-type User \
      --role a97b65f3-24c7-4388-baec-2e87135dc908 --scope $ACCT   # Cognitive Services User (Voice Live)
    ```

## 1. Configure

In `.env` (git-ignored; see `.env.example`):

```dotenv
FOUNDRY_PROJECT_ENDPOINT=https://<account>.services.ai.azure.com/api/projects/<project>
FOUNDRY_AGENT_MODEL=gpt-4o
FOUNDRY_VOICE_LIVE_ENDPOINT=https://<account>.services.ai.azure.com/
FOUNDRY_VOICE_MODEL=gpt-realtime
# AZURE_CLIENT_ID=<managed identity client id>   # set in deployment; omit for local az-login
```

## 2. Install the live extras

```bash
cd backend
python -m pip install -e ".[foundry,voice,dev]"
```

## 3. Register the agent (visibility/publish)

```bash
cd backend
python scripts/deploy_agent.py
# -> Registered agent: name=exec-coach version=1 id=exec-coach:1
```

This publishes the hosted agent (base instructions + Work-IQ tool) so it appears in the Foundry
portal. The runtime uses the in-process client for per-turn stance modulation; both share the same
base instructions.

## 4. Live text chat

```bash
cd backend
uvicorn src.api.app:app --reload
# POST /api/session/start, /api/coach/turn, /api/session/end, /api/session/reset
```

With `FOUNDRY_PROJECT_ENDPOINT` set, `/api/coach/turn` runs against gpt-4o: it grounds each turn in
the (mock) Work-IQ week profile and reflects signals back as questions, with per-user conversation
memory. Unset the var to run fully offline (EchoLLMClient).

## 5. Voice Live role-play

```bash
# Get the session plan for the counterpart phase:
curl -X POST http://localhost:8000/api/voice/roleplay/plan -H "Content-Type: application/json" \
  -d '{"user_id":"demo-user-1","stance":"strategist","mood":"overloaded","counterpart":"a sceptical senior stakeholder"}'
```

The plan returns the coaching instructions + voice/VAD config + model. The frontend opens the Voice
Live WebSocket (browser mic/speaker) using this plan; the backend `VoiceLiveSession`
(`backend/src/voice/voice_live.py`) owns connection lifecycle, the counterpart→debrief transition,
and session-safety limits. Audio streaming is browser↔Voice Live; the coaching policy, Work-IQ
grounding, and memory are shared with the text path (same coach, separate transport).

## 6. Verify

```bash
cd backend
python -m pytest -q                       # offline suite (live tests skip)
FOUNDRY_PROJECT_ENDPOINT=... python -m pytest tests/integration/test_live_agent.py   # live smoke
```

Live smoke asserts question-led, signal-grounded replies (eval harness), memory continuity, and
stance change on the same thread.

## Notes

- Keyless throughout; no keys in code/config/repo.
- One agent; stance/mood are per-turn context.
- Work-IQ is mocked behind `WorkIQProvider`; swap for a real connector with no agent/interface change.
- `MockWorkIQProvider(none_user_ids={...})` demonstrates the graceful no-signal path.
