# Backend — Executive Coaching Agent (POC)

Thin backend-for-frontend (BFF) plus the **single** coaching agent. Runs fully offline with a
deterministic echo client (no Foundry needed) so the coaching loop and the quality gates are
demonstrable and testable; set Foundry env vars to switch to the live client.

## Layout

```
src/
├── signals/         # Work-IQ provider boundary (Principle VI)
│   ├── provider.py      # WeekProfile + WorkIQProvider Protocol
│   ├── mock_provider.py # MockWorkIQProvider (reads fixture)
│   └── fixtures/week_profile.json
├── agent/           # The ONE coaching agent (Principle V)
│   ├── coach_agent.py   # CoachAgent singleton + turn/start/wrap_up/reset
│   ├── stance.py        # stance+mood+voice+signal prompt composition
│   ├── memory.py        # per-user thread + standing commitment + reset
│   ├── llm_client.py    # LLMClient Protocol + offline EchoLLMClient
│   ├── foundry_client.py# Foundry Agent Service seam (wire SDK here)
│   └── prompts/         # base + stance_* + mood_* + voice fragments
├── eval/            # transcript-quality harness (Principles I–IV)
│   └── transcript_checks.py
└── api/app.py       # FastAPI BFF: session start/turn/end/reset
```

## Run the tests (no Foundry required)

```bash
cd backend
python -m pip install -e ".[dev]"   # or: pip install pytest fastapi httpx
python -m pytest -q
```

## Run the API offline

```bash
cd backend
python -m pip install -e .          # fastapi + uvicorn
uvicorn src.api.app:app --reload
# POST /api/session/start, /api/coach/turn, /api/session/end, /api/session/reset
```

With `FOUNDRY_PROJECT_ENDPOINT` unset, the agent uses the offline `EchoLLMClient`. Set it (plus
`FOUNDRY_AGENT_MODEL`) and implement `FoundryLLMClient.complete()` to run against Microsoft
Foundry Agent Service.

## What is implemented vs. pending

- **Implemented & tested**: provider boundary + mock, stance/mood/voice prompt composition,
  per-user memory + reset, the single-agent abstraction, the transcript-eval harness, and the
  offline BFF (session/turn/end/reset) incl. the commitment→follow-up loop.
- **Pending (needs a live Foundry environment)**: `FoundryLLMClient` wiring, Voice Live
  role-play flow, and the web frontend. See `../specs/001-exec-coach-poc/tasks.md`.
