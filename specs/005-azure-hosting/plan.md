# Implementation Plan: Azure Hosting (Container Apps) (005)

**Branch**: `005-azure-hosting` | **Date**: 2026-06-24 | **Spec**: [spec.md](./spec.md)

## Summary

Containerise the FastAPI backend and Express/GDS frontend and deploy them to **Azure Container
Apps** in the existing `rg-execcoach-poc` (Sweden Central). The backend gets the 002 user-assigned
managed identity attached (keyless Foundry + AcrPull) and **internal** ingress; the frontend has
**external** ingress and calls the backend via its internal FQDN. Images are built with `az acr
build` (no local Docker). Verified live end-to-end against Foundry.

## Technical Context

- **Containers**: `backend/Dockerfile` (python:3.12-slim, `pip install .[foundry]`, uvicorn on
  8000); `frontend/Dockerfile` (node:20, `npm ci` + `npm run build`, express on 3000).
- **IaC**: `infra/registry.bicep` (ACR Basic + AcrPull for the identity; admin disabled);
  `infra/hosting.bicep` (Log Analytics + Container Apps env + backend + frontend apps).
- **Identity**: existing `id-execcoach` UAMI; backend sets `AZURE_CLIENT_ID` → keyless Foundry.
- **Build**: `az acr build` cloud build → ACR.
- **Constraints**: no secrets in repo/images; ACR admin disabled; managed identity for pull +
  Foundry; backend internal-only ingress; frontend the sole public surface.

## Constitution Check

| # | Principle | Compliance |
|---|-----------|------------|
| V | One agent | Hosting only; the single agent (003) is unchanged. |
| VI | Provider boundary | Unchanged; backend still grounds via the provider. |
| VII | Data stewardship | Keyless (managed identity) for ACR + Foundry; no secrets in repo/images; ACR admin off; backend not publicly exposed. |

**Result**: PASS.

## Project Structure

```text
backend/Dockerfile, backend/.dockerignore
frontend/Dockerfile, frontend/.dockerignore
infra/registry.bicep      # ACR + AcrPull
infra/hosting.bicep       # Log Analytics + Container Apps env + 2 apps
specs/005-azure-hosting/quickstart.md
```

## Deploy sequence

1. `az deployment group create` **registry.bicep** (needs `appIdentityPrincipalId`) → ACR + AcrPull.
2. `az acr build` backend + frontend → images in ACR.
3. `az deployment group create` **hosting.bicep** (identity name, ACR login server, image refs,
   Foundry endpoints, secure `sessionSecret`) → env + apps; outputs the public frontend URL.
4. Verify: open the frontend URL; complete a coach turn (live Foundry, keyless).

## Risks & mitigations

- **Image chicken-and-egg** → registry deployed first, images built, then apps.
- **ACR build log streaming Unicode crash on Windows** → use `--no-logs` / set `PYTHONIOENCODING=utf-8`;
  the build itself succeeds (verify via `az acr task list-runs`).
- **Cold start** → min 1 replica each; frontend shows a GOV.UK error on transient backend errors.

## Complexity Tracking

> No violations. Table intentionally empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|--------------------------------------|
| — | — | — |
