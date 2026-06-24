# Feature Specification: Foundry Infrastructure & Agent Runtime (POC)

**Feature Branch**: `002-foundry-infrastructure`

**Created**: 2026-06-24

**Status**: Draft

**Input**: User description: "Provision Azure AI Foundry infrastructure with Bicep (Foundry account, project, model deployment, Agent Service, Voice Live) using managed identity, RBAC, no keys, UK data residency; and wire the single coaching agent to Foundry via Microsoft Agent Framework"

## Overview

Provision the Azure platform the Executive Coaching Agent (feature `001`) runs on, as
Infrastructure-as-Code (Bicep), and wire the single coaching agent to it via Microsoft Agent
Framework. This is the seam that turns the offline POC into a Foundry-backed one. It is built
to UK public-sector expectations: managed identity, no keys in code, least-privilege RBAC,
**Sweden Central** residency (chosen for model availability; UK South available as a UK-resident
option), and optional private networking. Grounded design decisions and citations are
in [research.md](./research.md).

This feature satisfies the infrastructure side of Constitution Principle VII (data stewardship)
and unblocks `001`'s `FoundryLLMClient` and Voice Live tasks.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Provision Foundry from code, repeatably (Priority: P1)

A platform engineer deploys the whole Foundry stack (account, project, chat model deployment, and
— when Voice Live is enabled — a realtime model deployment) from Bicep into a Sweden Central
resource group, with no manual portal steps and no secrets.

**Why this priority**: Nothing else (agent wiring, Voice Live) can work without the platform.
This is the MVP of the feature.

**Independent Test**: Run `az bicep build` then `az deployment group what-if`/`validate`
against the templates; confirm they compile and resolve the resource graph.

**Acceptance Scenarios**:

1. **Given** the Bicep templates, **When** `az bicep build` runs, **Then** it compiles with no
   errors.
2. **Given** a target resource group in Sweden Central, **When** `az deployment group validate`
   runs with the example parameters, **Then** validation succeeds.
3. **Given** a successful deployment, **When** outputs are inspected, **Then** the Foundry
   project endpoint and the app's managed-identity principal id are emitted (no keys).

---

### User Story 2 - Keyless, least-privilege access (Priority: P1)

The coaching app authenticates to Foundry with a **managed identity** holding only the roles it
needs; no API keys exist in code, config, or the repo.

**Why this priority**: Public-sector security posture is a hard requirement (Constitution VII)
and must be designed in, not retrofitted.

**Independent Test**: Inspect the templates and app config; confirm no keys are referenced and
the role assignment is the `Foundry User` role (plus `Cognitive Services User` only where Voice
Live requires it).

**Acceptance Scenarios**:

1. **Given** the templates, **When** scanned, **Then** no account keys or connection strings are
   output, stored, or committed.
2. **Given** the role assignments, **When** inspected, **Then** the app identity holds the
   `Foundry User` role on the Foundry account (least privilege).
3. **Given** Voice Live is enabled, **When** its role assignment is inspected, **Then** the
   identity additionally holds `Cognitive Services User`, as the Voice Live API requires.

---

### User Story 3 - Wire the single coaching agent to Foundry (Priority: P1)

The application's `FoundryLLMClient` runs the one coaching agent against Foundry via Microsoft
Agent Framework, using the managed identity and one persistent thread per user — and the
offline `EchoLLMClient` still works when Foundry is not configured.

**Why this priority**: This is the payload — the platform exists to run the agent. It completes
the seam stubbed in `001`.

**Independent Test**: With Foundry env unset, the app uses `EchoLLMClient` and all `001` tests
still pass; with Foundry env set, `FoundryLLMClient` is selected and constructed.

**Acceptance Scenarios**:

1. **Given** no Foundry configuration, **When** the app builds its LLM client, **Then** it falls
   back to the offline `EchoLLMClient` and `001` behaviour is unchanged.
2. **Given** Foundry configuration is present, **When** the app builds its LLM client, **Then**
   it constructs the Agent-Framework-backed `FoundryLLMClient` with a managed-identity credential.
3. **Given** a user interacts twice, **When** their turns run, **Then** the same `agent_id` and
   the same per-user `thread_id` are used across both turns (single-agent contract).

---

### User Story 4 - Demo-safe and region-guarded (Priority: P2)

The stack deploys only to a Foundry-supported allow-listed region (default Sweden Central; UK
South available), can run with public networking for the demo, and exposes a parameter to switch
on private endpoints — with no real Work-IQ/tenant data anywhere.

**Why this priority**: The region guard and the public/private toggle make the design
production-honest while keeping the demo runnable; valuable but not blocking the core
provision/wire loop.

**Independent Test**: Set the region parameter to an unsupported region and confirm a guard
rejects it; toggle the private-networking parameter and confirm the template still compiles.

**Acceptance Scenarios**:

1. **Given** the location parameter, **When** set to a region not on the Foundry-supported
   allow-list, **Then** the template fails fast with a clear message.
2. **Given** the private-networking parameter is enabled, **When** `az bicep build` runs, **Then**
   it compiles with the private-endpoint configuration included.

---

### Edge Cases

- **Agent Service vs keyless conflict**: capability hosts currently require
  `disableLocalAuth: false`. The template MUST make this an explicit, parameterised, documented
  exception (not a silent default) with compensating controls noted.
- **AVM module drift**: the pinned AVM version MUST be explicit so a registry change cannot
  silently alter the deployment.
- **Foundry not yet provisioned**: the app MUST run offline (EchoLLMClient) without errors.
- **Missing role assignment**: if the identity lacks `Foundry User`, the app surfaces a clear
  auth error rather than falling back to keys.
- **Region not supported** (e.g. UK West): fail fast at template validation.
## Requirements *(mandatory)*

### Functional Requirements

**Infrastructure (Bicep)**

- **FR-001**: The system MUST provision, via Bicep, a Foundry account
  (`Microsoft.CognitiveServices/accounts`, kind `AIServices`), a Foundry project, and at least
  one chat model deployment (gpt-4o).
- **FR-001a**: When Voice Live is enabled, the system MUST also provision a realtime model
  deployment (e.g. `gpt-realtime`, SKU `GlobalStandard`) for the Voice Live interface.
- **FR-002**: The Bicep MUST provision the account as fully keyless (`disableLocalAuth: true`).
  BYO Agent Service capability hosts (Cosmos/AI Search/Storage) are deferred for the PoC because
  their key-listing path is incompatible with the subscription's enforced keyless policy (see
  research.md D2); per-user threads/memory are handled at the agent layer (feature `003`).
- **FR-003**: The Bicep MUST be hand-authored, keyless-compatible, and pin explicit resource API
  versions (no floating/latest). *(Revised from the original AVM pattern-module approach, which
  failed under the enforced keyless policy.)*
- **FR-004**: The templates MUST compile (`az bicep build`) and pass `az deployment group
  validate` with the provided example parameters.
- **FR-005**: The deployment MUST emit outputs for the Foundry project endpoint and the app's
  managed-identity principal id, and MUST NOT emit any account key or connection string.

**Identity & RBAC**

- **FR-006**: The app MUST authenticate using a managed identity; no API keys or connection
  strings may appear in code, parameters, outputs, or the repository.
- **FR-007**: The app identity MUST be granted the `Foundry User` role on the Foundry account
  (least privilege).
- **FR-008**: When Voice Live is enabled, the app identity MUST additionally be granted
  `Cognitive Services User`, as the Voice Live API requires both roles.
- **FR-009**: `disableLocalAuth` MUST be exposed as an explicit parameter; where the Agent
  Service requires it to be `false`, this MUST be documented as an exception with compensating
  controls.

**Residency & networking**

- **FR-010**: The deployment region MUST be constrained to a Foundry-supported allow-list
  (default **Sweden Central**; **UK South** included as a UK-resident option; UK West excluded),
  and MUST fail fast for unsupported regions.
- **FR-011**: Private networking (private endpoints + Private DNS zones) MUST be available behind
  a parameter, defaulting to public for the demo.

**Agent runtime (Microsoft Agent Framework)**

- **FR-012**: The application MUST implement `FoundryLLMClient` using Microsoft Agent Framework
  (`FoundryChatClient`) with a managed-identity credential.
- **FR-013**: The app MUST select `FoundryLLMClient` when Foundry configuration is present and
  fall back to the offline `EchoLLMClient` otherwise, with no change to `001` behaviour when
  unset.
- **FR-014**: The runtime MUST preserve the single-agent contract: one `agent_id` and one
  persistent `thread_id` per user across turns and modalities (consistent with `001` Principle V).
- **FR-015**: Importing the Foundry wiring MUST NOT require the Agent Framework package or a live
  Foundry environment to be present (lazy import), so the offline test suite still runs.

**Data stewardship**

- **FR-016**: No real Work-IQ or tenant data may be provisioned or referenced; the infra is for
  the agent runtime only.

### Key Entities *(include if feature involves data)*

- **Foundry Account**: the `AIServices` Cognitive Services account; governance boundary.
- **Foundry Project**: development/isolation boundary under the account.
- **Model Deployment**: gpt-4o (chat) and, when Voice Live is enabled, gpt-realtime (realtime).
- **App Managed Identity**: the principal the coaching app uses; holder of the Foundry data-plane
  role.
- **Role Assignment**: Foundry data-plane role (`Azure AI Developer` / `Foundry User`, same GUID)
  + `Cognitive Services User` for Voice Live.
- **Deployment Outputs**: project endpoint, identity principal id, realtime model name (no secrets).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `az bicep build` compiles the templates with zero errors and resolves the pinned
  AVM module.
- **SC-002**: `az deployment group validate` (Sweden Central, example params) succeeds.
- **SC-003**: Zero API keys or connection strings appear in templates, outputs, app config, or
  the repository (verified by scan).
- **SC-004**: The app identity holds exactly the `Foundry User` role (plus `Cognitive Services
  User` only when Voice Live is enabled) — no broader roles.
- **SC-005**: With Foundry env unset, all `001` tests still pass (offline fallback intact).
- **SC-006**: Switching the location parameter to a region not on the Foundry-supported
  allow-list fails validation with a clear message; Sweden Central (and UK South) succeed.
- **SC-007**: The same `agent_id` and per-user `thread_id` are used across a user's turns when
  running against Foundry.
- **SC-008**: When Voice Live is enabled, a realtime model deployment (e.g. `gpt-realtime`)
  provisions successfully alongside the chat model in the target region.

## Assumptions

- The default region is **Sweden Central**, chosen for the broadest Foundry/Azure OpenAI model
  availability. As a no-real-data POC this is acceptable; a real UK-government deployment handling
  personal/tenant data would revisit residency and pin **UK South** (a one-parameter change).
- A subscription/resource group and permission to assign roles exist at deploy time (deployment
  itself is performed by the operator, not by this repo).
- The POC may deploy with public networking; private endpoints are validated by compilation, not
  necessarily deployed for the demo.
- The account is deployed **fully keyless** (`disableLocalAuth: true`), matching the subscription's
  enforced policy; BYO Agent Service capability hosts are deferred (the agent layer in feature
  `003` owns per-user threads/memory).
- Microsoft Agent Framework (`agent-framework`) and the Foundry per-user-thread pattern are the
  runtime approach (research.md D1); the agent definition itself is feature `003`.
- Live deployment was performed and verified in subscription `ME-MngEnvMCAP580954-lestermarch-1`
  (Sweden Central): account + project + gpt-4o + gpt-realtime all `Succeeded`, keyless.
