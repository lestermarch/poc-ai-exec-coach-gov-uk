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

🚧 POC in active build. **Live on Microsoft Foundry** (Sweden Central, keyless):

- **Platform (002)** — account, project, gpt-4o + gpt-realtime, user-assigned managed identity,
  least-privilege RBAC, all via keyless Bicep. Deployed and verified.
- **Coaching agent (003)** — the single agent runs **live** on Foundry (Responses API): per-turn
  stance/mood modulation, deterministic Work-IQ grounding (mock provider) + a function tool,
  per-user conversation memory, and the registered hosted agent `exec-coach`. Live text chat and a
  **Voice Live** spoken role-play interface both verified against the cloud.
- **Web frontend (004)** — a **GOV.UK Design System** app (Express + Nunjucks + `govuk-frontend`,
  WCAG 2.2 AA): stance picker, week check-in, coach chat with example prompts, Voice Live call
  interface, and an exec dashboard that surfaces Work-IQ signals as **conversation hooks** (not
  readouts). Full journey verified end-to-end against the backend.
- **Azure hosting (005)** — both services run on **Azure Container Apps** (Sweden Central): a public
  GDS frontend and an internal FastAPI backend with the managed identity attached for keyless
  Foundry access. Built with `az acr build`; **verified live end-to-end** (public URL → backend →
  Foundry gpt-4o).
- **Core behaviour (001)** — Work-IQ provider boundary, stance/mood/voice prompt composition,
  per-user memory, and the transcript quality-eval harness, with an offline `EchoLLMClient` fallback.
- **Persistent memory (006)** — durable per-user memory in **Azure Cosmos DB** (serverless, keyless):
  sessions persist with **summaries**, **commitments** are tracked across sessions with status, the
  coach **follows up open commitments**, and a GDS UI lets you navigate **past sessions** and your
  **commitments** (surfaced on the dashboard too). Verified durable across restart, live, and deployed.
- **Voice call (007)** — a real in-browser **voice call** to the coach for the role-play →
  conversation-prep flow. Keyless relay (`Browser ⇄ Express WS ⇄ FastAPI WS ⇄ Azure Voice Live`,
  managed identity), UK English voice, server-VAD turn-taking, barge-in, and a live transcript. The
  agent opens the role-play in character and drops back into coach to debrief.

**64 offline tests pass; the live agent, persistent memory, and Voice Live call are all verified and
deployed to Azure.** See `specs/00{1..7}-*/`.

## Getting started (local, offline)

No cloud is required to run the app locally — the backend falls back to a deterministic
`EchoLLMClient` and an in-memory store when the Foundry/Cosmos environment variables are unset.

```bash
# Backend (FastAPI) — http://localhost:8000
cd backend
python -m pip install -e ".[dev]"
python -m pytest                       # offline test suite
python -m uvicorn api.app:app --app-dir src --port 8000

# Frontend (Express + GOV.UK Design System) — http://localhost:3000
cd frontend
npm install
npm run build
API_BASE_URL=http://localhost:8000 npm start
```

To run against Microsoft Foundry, copy `.env.example` to `.env` and fill in the Foundry/Voice Live
endpoints; the app authenticates with a managed identity (or your `az login`) — **no keys**.

## Deploy to Azure

Infrastructure is hand-authored Bicep (keyless throughout). See `infra/README.md` for the Foundry
platform and `specs/005-azure-hosting/quickstart.md` for the Azure Container Apps deployment.

## Repository layout

| Path | What |
| --- | --- |
| `backend/` | FastAPI BFF + the single coaching agent, Work-IQ provider, Voice Live bridge, eval harness |
| `frontend/` | GOV.UK Design System web app (Express + Nunjucks + `govuk-frontend`) |
| `infra/` | Keyless Bicep (Foundry account/project/models, identity, RBAC, Cosmos, Container Apps) |
| `specs/` | Spec-driven artifacts per feature (spec, plan, tasks, research) |
| `docs/` | Design doc and demo/eval prompt library (`docs/demo/`) |
| `.specify/` | spec-kit constitution, templates, and command prompts |

## Constraints

Public-sector / UK government department context. **No real Work-IQ data** is
used in the demo; tenant and data-handling restrictions apply (see the design
doc and constitution).

## Disclaimer

This is a **proof of concept** for demonstration and evaluation only. It is **not** a production
service, has **no authentication** (a single demo user), and uses **mocked** workplace data. Do not
connect real personal or workplace data, and do not use it to make real decisions about individuals.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). This project has adopted the
[Microsoft Open Source Code of Conduct](CODE_OF_CONDUCT.md). To report a security issue, see
[SECURITY.md](SECURITY.md).

## License

Licensed under the [MIT License](LICENSE).

## Trademarks

This project may contain trademarks or logos for projects, products, or services. Authorized use of
Microsoft trademarks or logos is subject to and must follow
[Microsoft's Trademark & Brand Guidelines](https://www.microsoft.com/en-us/legal/intellectualproperty/trademarks/usage/general).
Use of Microsoft trademarks or logos in modified versions of this project must not cause confusion or
imply Microsoft sponsorship. Any use of third-party trademarks or logos is subject to those
third-parties' policies. "GOV.UK" and the GOV.UK Design System are © Crown copyright and used under
the terms of their respective licences.
