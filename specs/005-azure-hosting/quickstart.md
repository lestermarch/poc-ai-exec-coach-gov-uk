# Quickstart — Deploy to Azure Container Apps (005)

Deploy the backend + frontend to Azure Container Apps, keyless, reusing the 002 platform. No local
Docker needed (`az acr build` builds in the cloud).

## Prerequisites

- The 002 platform deployed in `rg-execcoach-poc` (account, project, models, `id-execcoach` identity
  with Foundry + Voice Live roles).
- `az login`; the `containerapp` CLI is built in to recent Azure CLI.

## 1. Registry (ACR + AcrPull)

```bash
RG=rg-execcoach-poc
PRINCIPAL=$(az identity show -n id-execcoach -g $RG --query principalId -o tsv)

az deployment group create -g $RG -n execcoach-registry \
  -f infra/registry.bicep -p appIdentityPrincipalId=$PRINCIPAL
ACR=$(az deployment group show -g $RG -n execcoach-registry --query properties.outputs.acrName.value -o tsv)
```

## 2. Build the images (cloud build)

```bash
az acr build --registry $ACR --image exec-coach-backend:latest  --file backend/Dockerfile  backend
az acr build --registry $ACR --image exec-coach-frontend:latest --file frontend/Dockerfile frontend
# On Windows, add --no-logs if CLI log streaming throws a UnicodeEncodeError (the build still
# succeeds — verify with: az acr task list-runs -r $ACR --top 2 -o table).
```

## 3. Deploy the apps

```bash
LOGIN=$(az acr show -n $ACR --query loginServer -o tsv)
# Foundry account + project from the platform (002) deployment outputs:
ACCOUNT=<your-foundry-account>
PROJECT=<your-foundry-project>
PROJ=https://$ACCOUNT.services.ai.azure.com/api/projects/$PROJECT
VOICE=https://$ACCOUNT.services.ai.azure.com/

az deployment group create -g $RG -n execcoach-hosting -f infra/hosting.bicep -p \
  appIdentityName=id-execcoach \
  acrLoginServer=$LOGIN \
  backendImage="$LOGIN/exec-coach-backend:latest" \
  frontendImage="$LOGIN/exec-coach-frontend:latest" \
  foundryProjectEndpoint=$PROJ \
  foundryVoiceLiveEndpoint=$VOICE \
  sessionSecret=$(python -c "import secrets;print(secrets.token_hex(16))")

# Public URL:
az deployment group show -g $RG -n execcoach-hosting --query properties.outputs.frontendUrl.value -o tsv
```

## 4. Verify

Open the frontend URL, pick a stance + mood, and send a message — the deployed backend answers via
Foundry (gpt-4o) using its managed identity (keyless). The backend is internal-only; the frontend is
the sole public surface.

## Redeploy after code changes

Re-run step 2 (`az acr build`) to push new images, then restart the apps (or re-run step 3):

```bash
az containerapp update -g $RG -n ca-execcoach-backend  --image $LOGIN/exec-coach-backend:latest
az containerapp update -g $RG -n ca-execcoach-frontend --image $LOGIN/exec-coach-frontend:latest
```

## Teardown

```bash
az group delete -n rg-execcoach-poc --yes   # removes ALL POC resources (platform + hosting)
```
