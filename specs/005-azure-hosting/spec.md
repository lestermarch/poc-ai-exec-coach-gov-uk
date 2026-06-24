# Feature Specification: Azure Hosting (Container Apps) (POC)

**Feature Branch**: `005-azure-hosting`

**Created**: 2026-06-24

**Status**: Draft

**Input**: User description: "Containerise and deploy the backend (FastAPI) and frontend (Express/GDS) to Azure Container Apps, keyless, with the existing managed identity attached to the backend for Foundry access"

## Overview

Host the Executive Coaching app on **Azure Container Apps**: a public **frontend** (Express/GDS) and
an internal **backend** (FastAPI). The backend runs with the existing user-assigned **managed
identity** (002) so it keeps calling Foundry **keyless**; the frontend reaches the backend over
internal ingress and is the only public surface. Images are built with `az acr build` (no local
Docker) and pushed to an ACR; everything is deployed to the existing `rg-execcoach-poc` in Sweden
Central. Keep it simple — one environment, two apps.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The app is reachable on a public URL (Priority: P1)

A reviewer opens the public frontend URL and can complete the coaching journey, which is served by
the deployed backend talking to live Foundry.

**Independent Test**: Browse the frontend URL; complete stance → check-in → a coach turn; confirm a
live, question-led reply.

**Acceptance Scenarios**:

1. **Given** the deployment, **When** the frontend URL is opened, **Then** the GDS landing page is
   served over HTTPS.
2. **Given** a coach turn, **When** it is sent, **Then** the backend answers via Foundry (gpt-4o)
   using its managed identity (no keys).
3. **Given** the backend, **When** inspected, **Then** it has **internal** ingress only (not public).

### User Story 2 - Keyless and reproducible (Priority: P1)

The deployment uses managed identity throughout (ACR pull + Foundry), no secrets baked into images,
and is defined as Bicep + Dockerfiles so it can be rebuilt and redeployed.

**Acceptance Scenarios**:

1. **Given** the container apps, **When** they pull images, **Then** they use the managed identity
   (AcrPull) — the ACR admin user is disabled.
2. **Given** the backend, **When** it calls Foundry, **Then** it uses the managed identity
   (`AZURE_CLIENT_ID`); no Foundry keys exist.
3. **Given** the repo, **When** inspected, **Then** no secrets are committed; the session secret is
   passed as a deploy-time secure parameter / container secret.

### Edge Cases

- Backend cold start / image pull delay → frontend shows a GOV.UK-styled error and does not lose the
  user's message.
- Foundry endpoint unset → backend falls back to the offline echo client (still serves the journey).

## Requirements *(mandatory)*

- **FR-001**: The backend and frontend MUST each be containerised (Dockerfiles) and built via
  `az acr build` to an ACR (no local Docker required).
- **FR-002**: Hosting MUST be Bicep: an ACR (+ AcrPull for the app identity), a Log Analytics
  workspace, a Container Apps managed environment, and two container apps.
- **FR-003**: The backend container app MUST have the existing user-assigned managed identity
  attached and set `AZURE_CLIENT_ID`, so it calls Foundry keyless; ingress MUST be **internal**.
- **FR-004**: The frontend container app MUST have **external** ingress and reach the backend via
  its internal FQDN (`API_BASE_URL`).
- **FR-005**: Images MUST be pulled using the managed identity (AcrPull); the ACR admin user MUST be
  disabled.
- **FR-006**: No secrets in the repo or images; the frontend session secret MUST be a secure deploy
  parameter surfaced as a container secret.
- **FR-007**: The deployment MUST target the existing `rg-execcoach-poc` (Sweden Central) and reuse
  the 002 platform + identity.

## Success Criteria *(mandatory)*

- **SC-001**: The public frontend URL serves the GDS app over HTTPS.
- **SC-002**: A coach turn through the deployed apps returns a live Foundry reply (keyless).
- **SC-003**: The backend ingress is internal-only; the frontend is the sole public surface.
- **SC-004**: No keys/secrets in the repo or images; ACR admin disabled; managed identity used for
  ACR pull and Foundry.

## Assumptions

- The 002 platform (account, project, models, identity with Foundry + Voice Live roles) is deployed.
- Demo-grade scale (min 1 replica per app); single environment; no custom domain/TLS beyond the
  default Container Apps certificate.
- `az acr build` (cloud build) is used so no local Docker is required.
