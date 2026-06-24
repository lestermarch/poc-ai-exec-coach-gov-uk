# Implementation Plan: Foundry Infrastructure & Agent Runtime (002)

**Branch**: `002-foundry-infrastructure` | **Date**: 2026-06-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/002-foundry-infrastructure/spec.md`

> **Revision (2026-06-24, post-deployment)**: The deployment subscription enforces keyless auth
> (`disableLocalAuth=true`) via Azure Policy. The AVM pattern module's BYO-capability-host setup
> lists account keys and therefore failed. We pivoted to **hand-authored, fully keyless** Bicep
> (account + project + gpt-4o), deferring BYO Agent Service capability hosts for the PoC. The
> `disableLocalAuth: false` exception below is consequently **resolved/withdrawn** (we are fully
> keyless). The stack is deployed and verified live (see research.md D2). References to the AVM
> pattern module elsewhere in this plan reflect the original approach and are retained for history.

## Summary

Provision Azure AI Foundry (account, project, gpt-4o model deployment) as **hand-authored,
keyless** Bicep, with a user-assigned managed identity, least-privilege Foundry data-plane RBAC,
and **Sweden Central** residency (region allow-listed; UK South available). Then wire the single
coaching agent's `FoundryLLMClient` to Foundry via Microsoft Agent Framework, preserving the
offline `EchoLLMClient` fallback. Verification is `az bicep build` + `az deployment group validate`
+ a successful live `az deployment group create`, and the unchanged `001` offline test suite.

## Technical Context

**Language/Version**: Bicep (compiled with Bicep CLI 0.39+, Azure CLI 2.87+); Python 3.12 for
the `FoundryLLMClient` wiring.

**Primary Dependencies**: AVM `avm/ptn/ai-ml/ai-foundry:0.7.0` (and transitively
`avm/res/cognitive-services/account`); Microsoft Agent Framework (`agent-framework`,
`agent_framework.foundry.FoundryChatClient`); `azure-identity` (`ManagedIdentityCredential`).

**Storage**: Foundry-managed (Cosmos DB thread storage + AI Search vector store provisioned by
the pattern module's associated resources). No app-owned database in the POC.

**Testing**: `az bicep build` (compile) + `az deployment group validate`/`what-if` for IaC;
`pytest` for the offline fallback + single-agent contract. Live Foundry integration test is
operator-run (marked, skipped without env).

**Target Platform**: Azure (Sweden Central by default; UK South available). App runs as a service with a managed identity.

**Project Type**: Infrastructure-as-Code + a thin runtime-wiring change to the existing backend.

**Performance Goals**: N/A (provisioning). Demo-grade.

**Constraints**: region allow-listed (default Sweden Central; UK South available; UK West
excluded); managed identity, no keys; least-privilege RBAC (`Foundry
User`, + `Cognitive Services User` for Voice Live); pinned AVM version; `disableLocalAuth`
parameterised (documented `false` exception for capability hosts); offline fallback intact.

**Scale/Scope**: One Foundry account/project, one model deployment, one app identity. Single
demo workload.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | How this feature complies |
|---|-----------|---------------------------|
| V | One agent, many stances | Runtime wiring preserves one `agent_id` + one `thread_id` per user (FR-014); infra provisions a single agent/project, not per-stance resources. |
| VI | Signals behind a provider boundary | Unaffected; infra provisions the agent runtime only, never a Work-IQ data source (FR-016). |
| VII | Public-sector data stewardship | Managed identity, no keys (FR-006), least-privilege `Foundry User` (FR-007/008), region allow-listed default Sweden Central / UK South available (FR-010), private-networking option (FR-011), no real data (FR-016). |

**Result**: PASS. One justified exception is tracked below (Complexity Tracking):
`disableLocalAuth: false` required by the Agent Service capability host.

## Project Structure

### Documentation (this feature)

```text
specs/002-foundry-infrastructure/
├── spec.md
├── plan.md          # this file
├── research.md      # grounded decisions + citations
├── quickstart.md    # deploy/validate instructions
└── tasks.md         # /speckit.tasks output
```

### Source Code (repository root)

```text
infra/
├── main.bicep                  # subscription/RG-scoped entry; guards region; calls modules
├── main.bicepparam             # example parameters (Sweden Central, public networking)
├── modules/
│   ├── foundry.bicep           # wraps avm/ptn/ai-ml/ai-foundry (account, project, model, caphosts)
│   ├── identity.bicep          # user-assigned managed identity
│   └── rbac.bicep              # Foundry User (+ Cognitive Services User for Voice Live)
└── README.md                   # what deploys, how to validate, the disableLocalAuth exception

backend/
└── src/agent/foundry_client.py # FoundryLLMClient via Microsoft Agent Framework (lazy import)
```

**Structure Decision**: New top-level `infra/` for Bicep (standard Azure convention), plus a
single-file change to the existing `backend/src/agent/foundry_client.py`. The BFF already selects
the client by env (`api/app.py`), so no API changes are needed.

## Phase 0 — Research

Complete in [research.md](./research.md): D1 Agent Framework over Foundry; D2 Bicep resource
model + AVM pattern module; D3 identity/RBAC/keyless posture (incl. the `disableLocalAuth`
exception); D4 residency + networking; D5 Voice Live. All grounded with citations.

## Phase 1 — Design & Deliverables

1. **`infra/` Bicep** using the pinned AVM pattern module; user-assigned identity; RBAC module;
   region guard; `disableLocalAuth` + private-networking parameters; outputs (project endpoint,
   identity principal id) with **no secrets**.
2. **`infra/main.bicepparam`** example for Sweden Central / public networking.
3. **`infra/README.md`** + **`quickstart.md`**: `az bicep build`, `az deployment group validate`,
   role notes, and the documented `disableLocalAuth` exception.
4. **`FoundryLLMClient`** (Agent Framework) with lazy imports and the env-driven fallback.
5. **Re-check Constitution**: confirm no keys, least-privilege, region allow-listed, single-agent
   contract preserved.

## Implementation strategy (for `/speckit.tasks`)

1. **Identity + region guard** (US2/US4 foundations).
2. **Foundry module via AVM** (US1) — account/project/model/caphosts.
3. **RBAC module** (US2) — `Foundry User` (+ Voice Live role behind a flag).
4. **Params + outputs + region guard** (US1/US4) and `az bicep build`/`validate`.
5. **Private-networking toggle** (US4) — compile-verified.
6. **`FoundryLLMClient` wiring** (US3) — Agent Framework, lazy import, offline fallback; keep
   `001` tests green.
7. **Docs**: `infra/README.md`, `quickstart.md`, secret-scan check.

## Complexity Tracking

No constitution violations in the delivered design. The original `disableLocalAuth: false`
exception (below) was **withdrawn**: we deploy fully keyless (`disableLocalAuth: true`) by dropping
the BYO Agent Service capability hosts that required it. Retained for history:

| Violation (withdrawn) | Original reason | Resolution |
|-----------------------|-----------------|------------|
| ~~`disableLocalAuth: false` on the Foundry account~~ | The AVM BYO capability host listed account keys, requiring local auth. | Resolved by hand-authoring keyless resources and deferring BYO capability hosts — the account is now `disableLocalAuth: true`, matching the subscription's enforced policy. |
