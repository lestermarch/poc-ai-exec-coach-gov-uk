# Quickstart — Foundry Infrastructure & Agent Runtime (002)

Provision Azure AI Foundry and switch the coaching app from the offline echo client to the
Foundry-backed Microsoft Agent Framework client.

## Prerequisites

- Azure CLI 2.87+ and Bicep 0.39+ (`az bicep version`)
- An Azure subscription + permission to create resources and assign roles
- `az login`

## 1. Validate the templates (no deployment)

```bash
az bicep build --file infra/main.bicep
az group create -n rg-execcoach -l swedencentral
az deployment group validate -g rg-execcoach -f infra/main.bicep -p infra/main.bicepparam
```

Expected: build compiles with zero errors; validate reports `Succeeded`.

## 2. Deploy

```bash
az deployment group create -g rg-execcoach -f infra/main.bicep -p infra/main.bicepparam \
  --query properties.outputs
```

Note the outputs: `foundryProjectName`, `foundryAccountName`, `appIdentityClientId`.

## 3. Point the app at Foundry

In `.env` (git-ignored; see `.env.example`):

```dotenv
FOUNDRY_PROJECT_ENDPOINT=https://<account>.services.ai.azure.com/api/projects/<project>
FOUNDRY_AGENT_MODEL=gpt-4o
AZURE_CLIENT_ID=<appIdentityClientId>
```

The backend (`backend/src/api/app.py`) automatically selects `FoundryLLMClient` when
`FOUNDRY_PROJECT_ENDPOINT` is set; otherwise it uses the offline `EchoLLMClient`.

## 4. Install the live dependencies (only in a Foundry environment)

```bash
cd backend
python -m pip install -e ".[foundry]"   # agent-framework + azure-identity
```

## 5. Run

```bash
cd backend
uvicorn src.api.app:app --reload
```

The app must run with the user-assigned managed identity (`AZURE_CLIENT_ID`) so it authenticates
to Foundry without keys. One agent + one thread per user is preserved (the app passes each user's
`thread_id` from `memory.py`).

## Switching to UK data residency

Set `param location = 'uksouth'` in `infra/main.bicepparam` (allow-listed). No template changes
needed.

## Reset / teardown

```bash
az group delete -n rg-execcoach --yes
```
