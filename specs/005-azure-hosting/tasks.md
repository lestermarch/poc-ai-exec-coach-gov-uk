# Tasks: Azure Hosting (Container Apps) (005)

**Input**: Design documents from `specs/005-azure-hosting/`

**Tests**: Verification is `az bicep build` (compile) + a live deploy smoke (public URL serves the
GDS app; a coach turn returns a live Foundry reply, keyless).

## Phase 1: Containerise

- [x] T001 `backend/Dockerfile` (python:3.12-slim, `pip install .[foundry]` + uvicorn; runs `uvicorn api.app:app --app-dir src --host 0.0.0.0 --port 8000`) + `backend/.dockerignore`.
- [x] T002 `frontend/Dockerfile` (node:20, `npm ci` + `npm run build`, runs `node app/server.js` on 3000) + `frontend/.dockerignore`.

## Phase 2: IaC

- [x] T003 `infra/registry.bicep`: ACR (Basic, admin disabled) + AcrPull for the app identity; outputs name + login server.
- [x] T004 `infra/hosting.bicep`: Log Analytics + Container Apps managed environment + backend app (UAMI attached, internal ingress 8000, Foundry env incl. `AZURE_CLIENT_ID`) + frontend app (external ingress 3000, `API_BASE_URL`=backend internal FQDN, session secret) ; both pull via the UAMI.
- [x] T005 Compile both with `az bicep build`.

## Phase 3: Build & Deploy

- [x] T006 Deploy `registry.bicep` to `rg-execcoach-poc` (pass `appIdentityPrincipalId`).
- [x] T007 `az acr build` backend + frontend images to the ACR.
- [x] T008 Deploy `hosting.bicep` (identity name, ACR login server, image refs, Foundry project + voice endpoints, secure `sessionSecret`).

## Phase 4: Verify

- [x] T009 Public frontend URL serves the GDS landing page over HTTPS (SC-001).
- [x] T010 A coach turn through the deployed apps returns a live Foundry reply, keyless (SC-002).
- [x] T011 Confirm backend ingress is internal-only; ACR admin disabled; no secrets in repo/images (SC-003/004).
- [x] T012 Write `specs/005-azure-hosting/quickstart.md` (the 3-step deploy + verify).

## Notes

- `az acr build` cloud build (no local Docker). On Windows, use `--no-logs` if CLI log streaming
  hits a Unicode error; the build still succeeds (check `az acr task list-runs`).
- Reuses the 002 platform + `id-execcoach` identity (which already holds Foundry + Voice Live roles).
- All keyless: managed identity for ACR pull and Foundry; ACR admin disabled.

> Status: **deployed and verified live** — frontend public URL serves the app; a coach turn returns
> a live Foundry reply via the backend's managed identity.
