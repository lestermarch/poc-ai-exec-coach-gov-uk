# Infrastructure (Bicep) — Azure AI Foundry

Infrastructure-as-Code for the Executive Coaching Agent POC. Provisions Azure AI Foundry and the
least-privilege identity the app uses — keyless, region-guarded, and AVM-based.

## What deploys

| Resource | Via |
|----------|-----|
| Foundry account (`AIServices`), project, model deployment, **Agent Service** capability hosts, and associated thread/vector/storage resources (Cosmos DB, AI Search, Storage, Key Vault) | AVM pattern module `avm/ptn/ai-ml/ai-foundry:0.7.0` (`modules/foundry.bicep`) |
| User-assigned **managed identity** for the app | `modules/identity.bicep` |
| **RBAC**: `Foundry User` on the account (+ `Cognitive Services User` when Voice Live is enabled) | `modules/rbac.bicep` |

Entry point: `main.bicep` (resource-group scoped). Example parameters: `main.bicepparam`.

## Key decisions (see `../specs/002-foundry-infrastructure/research.md`)

- **One agent, one project** — not per-stance resources (Constitution Principle V).
- **Keyless** — the app authenticates with its managed identity; no keys are output or stored
  (Principle VII). Uses the renamed **`Foundry User`** role, *not* `Cognitive Services *` /
  `Azure AI Developer` (which the Foundry docs say not to use). Voice Live is the one exception:
  it additionally needs `Cognitive Services User`.
- **Region** — default **Sweden Central** (best model availability); allow-listed (UK South also
  permitted; **UK West excluded**). Switch to `uksouth` for UK data residency in a real
  deployment — a one-parameter change.
- **Pinned AVM version** — no floating/latest.

## ⚠️ Documented exception: `disableLocalAuth`

The security ideal is `disableLocalAuth: true`. As of mid-2026 the Foundry **Agent Service
capability host** requires `disableLocalAuth: false` (its internal service-to-service calls do
not yet support Entra-only auth). We therefore default it to `false` and apply **compensating
controls**: managed-identity-only user-plane access, no keys distributed to clients, network ACLs
default-deny, and (optional) private endpoints. Flip to `true` once the platform supports it.

## Verify (no deployment)

```bash
# Compile + restore + type-check the AVM module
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
