# Infrastructure (Bicep) — Azure AI Foundry

Infrastructure-as-Code for the Executive Coaching Agent POC. Provisions Azure AI Foundry and the
least-privilege identity the app uses — **fully keyless** and region-guarded. Hand-authored
(custom Bicep) rather than the AVM pattern module, because this subscription enforces keyless auth
(see "Why custom Bicep" below).

## What deploys

| Resource | Via |
|----------|-----|
| Foundry account (`AIServices`, keyless), Foundry project, gpt-4o model deployment | `modules/foundry.bicep` (hand-authored) |
| User-assigned **managed identity** for the app | `modules/identity.bicep` |
| **RBAC**: Foundry data-plane role (+ `Cognitive Services User` when Voice Live is enabled) | `modules/rbac.bicep` |

Entry point: `main.bicep` (resource-group scoped). Example parameters: `main.bicepparam`.

## Why custom Bicep (not the AVM pattern module)

The AVM `avm/ptn/ai-ml/ai-foundry` standard-agent-setup creates BYO resource *connections that
list account keys*. On a subscription that **enforces keyless auth** (`disableLocalAuth=true` via
Azure Policy), that key-listing step fails (`"Failed to list key. disableLocalAuth is set to be
true"`, observed live). For the PoC we hand-author the keyless-compatible core (account + project
+ model) instead. BYO Agent Service capability hosts (Cosmos-backed threads, AI Search) are
deferred — Agent Framework persists per-user threads via the project for the demo. In a
subscription that permits local auth, the AVM pattern module remains a good choice.

## Key decisions (see `../specs/002-foundry-infrastructure/research.md`)

- **One agent, one project** — not per-stance resources (Constitution Principle V).
- **Fully keyless** — `disableLocalAuth: true`; the app authenticates with its managed identity;
  no keys are output or stored (Principle VII). The data-plane role GUID
  `64702f94-…` surfaces as **`Azure AI Developer`** in some tenants and **`Foundry User`** in
  others (same GUID). Voice Live additionally needs `Cognitive Services User`.
- **Region** — default **Sweden Central** (best model availability); allow-listed (UK South also
  permitted; **UK West excluded**). Switch to `uksouth` for UK data residency — a one-parameter
  change.

## Verified live deployment

Deployed and verified 2026-06-24 to subscription `ME-MngEnvMCAP580954-lestermarch-1`
(`rg-execcoach-poc`, Sweden Central): account `aiexeccoachyeppgw` (`disableLocalAuth: true`),
project `execcoach-proj`, gpt-4o — all `Succeeded`; identity granted the data-plane +
`Cognitive Services User` roles.

## Verify (no deployment)

```bash
# Compile + type-check
az bicep build --file infra/main.bicep

# Server-side preflight validation against a resource group
az group create -n rg-execcoach -l swedencentral
az deployment group validate -g rg-execcoach -f infra/main.bicep -p infra/main.bicepparam
```

Both are run in CI/locally; this repo's templates pass both (compile clean; validate
`Succeeded` in Sweden Central).

## Deploy (operator, in-tenant)

```bash
az deployment group create -g rg-execcoach -f infra/main.bicep -p infra/main.bicepparam
```

Then point the app at Foundry by setting (see `../.env.example`):

```dotenv
FOUNDRY_PROJECT_ENDPOINT=<from deployment outputs>
FOUNDRY_AGENT_MODEL=gpt-4o
AZURE_CLIENT_ID=<app managed identity client id, from outputs>
```

With those set, the backend selects `FoundryLLMClient` (Microsoft Agent Framework); unset, it
runs the offline `EchoLLMClient`.

## Outputs (no secrets)

`foundryAccountName`, `foundryProjectName`, `appIdentityPrincipalId`, `appIdentityClientId`.
No keys or connection strings are emitted.
