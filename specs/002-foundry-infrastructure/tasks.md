# Tasks: Foundry Infrastructure & Agent Runtime (002)

**Input**: Design documents from `specs/002-foundry-infrastructure/`

**Prerequisites**: plan.md, spec.md, research.md

**Tests**: Verification here is IaC compile/validate (`az bicep build`, `az deployment group
validate`) plus the unchanged `001` offline test suite and a single-agent-contract test for the
runtime wiring. A live Foundry integration test is operator-run and skipped without env.

**Organization**: Grouped by user story. Default region is **Sweden Central** (allow-listed; UK
South available).

## Format: `[ID] [P?] [Story] Description`

## Path Conventions

`infra/` (Bicep) and `backend/src/agent/` (runtime wiring) at repo root.

---

## Phase 1: Setup

- [ ] T001 Create `infra/` with `modules/` and a `README.md` placeholder.
- [ ] T002 [P] Add an `infra/.bicepconfig`-friendly note (use public MCR AVM registry; no
  custom config required).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The identity and region-guard primitives every other module depends on.

- [ ] T003 Implement the user-assigned managed identity in `infra/modules/identity.bicep`
  (outputs `principalId`, `resourceId`, `clientId`).
- [ ] T004 Implement a region allow-list guard in `infra/main.bicep` using
  `@allowed(['swedencentral','uksouth'])` on the `location` param (default `swedencentral`),
  so unsupported regions fail fast (FR-010, SC-006).
- [ ] T005 [P] Define top-level params in `infra/main.bicep` (`baseName`, `location`,
  `modelName`, `modelVersion`, `modelCapacity`, `enableVoiceLive` bool, `enablePrivateNetworking`
  bool, `disableLocalAuth` bool defaulting to `false` with a documented reason).

**Checkpoint**: Identity + guarded params compile.

---

## Phase 3: User Story 1 - Provision Foundry from code (Priority: P1) 🎯 MVP

**Goal**: Bicep provisions the Foundry account, project, model deployment, and Agent Service
capability hosts via the pinned AVM pattern module.

**Independent Test**: `az bicep build` compiles and resolves the AVM module; `az deployment
group validate` (Sweden Central) succeeds.

- [ ] T006 [US1] Implement `infra/modules/foundry.bicep` wrapping
  `br:mcr.microsoft.com/bicep/avm/ptn/ai-ml/ai-foundry:0.7.0` with `baseName`, `location`,
  `allowProjectManagement: true`, `createCapabilityHosts: true`, the model deployment, project
  name/displayName, and `disableLocalAuth` passthrough.
- [ ] T007 [US1] Wire `foundry.bicep` into `infra/main.bicep`; surface outputs: project endpoint,
  account name/id (NO keys) (FR-005).
- [ ] T008 [US1] Author `infra/main.bicepparam` with Sweden Central + a gpt-4o deployment +
  public networking.
- [ ] T009 [US1] Verify: `az bicep build --file infra/main.bicep` compiles with zero errors
  (SC-001).

**Checkpoint**: The platform compiles and validates — MVP of the feature.

---

## Phase 4: User Story 2 - Keyless, least-privilege access (Priority: P1)

**Goal**: Managed identity holds only `Foundry User` (+ `Cognitive Services User` for Voice
Live); no keys anywhere.

**Independent Test**: Inspect templates/outputs — no keys; role assignment is `Foundry User`.

- [ ] T010 [US2] Implement `infra/modules/rbac.bicep`: assign `Foundry User`
  (`64702f94-c441-49e6-a78b-ef80e0188fee`) to the identity on the Foundry account (FR-007).
- [ ] T011 [US2] Conditionally assign `Cognitive Services User`
  (`a97b65f3-24c7-4388-baec-2e87135dc908`) when `enableVoiceLive` is true (FR-008).
- [ ] T012 [US2] Wire `rbac.bicep` into `infra/main.bicep`; confirm no key/connection-string
  outputs anywhere (FR-005/FR-006).
- [ ] T013 [P] [US2] Secret-scan the `infra/` tree and params: zero keys/connection strings
  (SC-003).

**Checkpoint**: US1 + US2 — provisioned and keyless.

---

## Phase 5: User Story 3 - Wire the single agent to Foundry (Priority: P1)

**Goal**: `FoundryLLMClient` runs the one agent via Microsoft Agent Framework with a
managed-identity credential; offline `EchoLLMClient` fallback intact.

**Independent Test**: Foundry env unset → `001` tests pass (EchoLLMClient); env set →
`FoundryLLMClient` constructed.

- [ ] T014 [US3] Implement `FoundryLLMClient` in `backend/src/agent/foundry_client.py` using
  `agent_framework.foundry.FoundryChatClient` + `azure.identity` managed-identity credential;
  **lazy imports** so the module imports without the package/Foundry present (FR-012, FR-015).
- [ ] T015 [US3] Ensure one agent + one `thread_id` per user is honoured (reuse `001` memory's
  `thread_id`); pass it on each call (FR-014, SC-007).
- [ ] T016 [US3] Confirm `backend/src/api/app.py` selects `FoundryLLMClient` when
  `FOUNDRY_PROJECT_ENDPOINT` is set, else `EchoLLMClient` (already wired — add a regression test).
- [ ] T017 [P] [US3] Unit test in `backend/tests/unit/test_client_selection.py`: env unset →
  Echo; env set → Foundry client type (constructed lazily, no network) (SC-005).
- [ ] T018 [US3] Add `requirements`/optional-dependency extra `foundry` (`agent-framework`,
  `azure-identity`) to `backend/pyproject.toml` (not installed by default).

**Checkpoint**: US1-US3 — provisioned, keyless, and the agent runs on Foundry (live) / offline.

---

## Phase 6: User Story 4 - Region guard & private networking (Priority: P2)

**Goal**: Region allow-list enforced; private endpoints available behind a parameter.

**Independent Test**: Unsupported region fails validate; private-networking param still compiles.

- [ ] T019 [US4] Confirm the region guard (T004) rejects e.g. `ukwest` and accepts
  `swedencentral`/`uksouth` (SC-006).
- [ ] T020 [US4] Add private-networking passthrough in `infra/modules/foundry.bicep`
  (`enablePrivateNetworking` → AVM `networking` + private DNS zone params) and verify
  `az bicep build` still compiles (FR-011).

**Checkpoint**: All stories compile/validate.

---

## Phase 7: Polish & Cross-Cutting

- [ ] T021 [P] Write `infra/README.md`: what deploys, `az bicep build`/`validate`/`deploy`
  commands, role notes, and the documented `disableLocalAuth: false` exception + compensating
  controls.
- [ ] T022 [P] Write `specs/002-foundry-infrastructure/quickstart.md` (deploy/validate flow,
  env vars to switch the app from Echo to Foundry).
- [ ] T023 Update root `README.md` + `.env.example` for the Foundry/Agent Framework path.
- [ ] T024 Run the full `001` test suite to confirm the offline fallback is unbroken (SC-005).

---

## Dependencies & Execution Order

- Setup (P1) → Foundational (identity + region guard) → US1 (Foundry module) → US2 (RBAC) →
  US3 (agent wiring) → US4 (networking) → Polish.
- US3 (Python wiring) is independent of the Bicep and can proceed in parallel with US1/US2.

## Implementation Strategy

MVP = Setup + Foundational + US1 (compiles/validates) + US2 (keyless) + US3 (agent runs). US4 and
Polish follow. Live deployment is operator-run in-tenant; this repo guarantees compile/validate
and the offline fallback.

## Notes

- Pinned AVM: `avm/ptn/ai-ml/ai-foundry:0.7.0` (no floating versions).
- `disableLocalAuth: false` is the documented capability-host exception (see plan Complexity
  Tracking); flip to `true` when the platform supports Entra-only caphost auth.
- No real Work-IQ/tenant data is provisioned (FR-016).
