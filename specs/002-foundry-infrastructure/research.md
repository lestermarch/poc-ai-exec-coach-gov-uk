# Phase 0 Research — Foundry Infrastructure & Agent Runtime (002)

**Feature**: `002-foundry-infrastructure` | **Date**: 2026-06-24

Grounded in a cited research pass against Microsoft Learn, `microsoft-foundry/foundry-samples`,
`Azure/bicep-registry-modules` (AVM), and `microsoft/agent-framework`. Decisions below resolve
the open choices for provisioning Azure AI Foundry and wiring the single coaching agent.

---

## D1. Agent runtime — Microsoft Agent Framework over Foundry (DECISION)

**Decision**: Use **Microsoft Agent Framework** (`pip install agent-framework`,
`agent_framework.foundry.FoundryChatClient`) as the orchestration/SDK layer, running against
**Azure AI Foundry Agent Service** for hosting, identity, and thread/state persistence. They
are **complementary**, not alternatives.

**Rationale**: Foundry docs explicitly list Agent Framework as a supported way to build agents;
the framework keeps our existing `LLMClient` seam clean (we implement one `FoundryLLMClient`),
and Foundry persists per-user threads in Cosmos DB via the capability host — which is exactly
our single-agent/one-thread-per-user contract (001 Principle V, FR-013).

**Single persistent per-user thread pattern**: define ONE agent (instructions + model); create
one `thread_id` per user on first interaction; store `user_id → thread_id` in app memory
(001 `memory.py`); resume by passing `thread_id`. Foundry maintains history server-side.

**Status caveat**: Agent Framework is production-targeted but pre-1.0; Foundry Agent Service is
**GA for Prompt Agents**, **preview for Hosted agents**. For the POC we use a Prompt-Agent-style
single agent + per-user threads (the GA path).

**Alternatives considered**: Foundry Agent Service SDK directly (rejected: less future-proof,
duplicates orchestration we may grow); LangGraph / OpenAI Agents SDK (rejected: not the
Microsoft-strategic path for this client).

> Citations: `microsoft/agent-framework:README.md`;
> `learn.microsoft.com/azure/ai-foundry/agents/overview`;
> `learn.microsoft.com/azure/ai-foundry/agents/concepts/limits-quotas-regions`.

---

## D2. Bicep resource model

**Decision**: Provision via the AVM **pattern** module `avm/ptn/ai-ml/ai-foundry:0.7.0`, which
wraps the account, project, model deployment, capability hosts, associated resources (Storage,
Cosmos DB for threads, AI Search), and RBAC. Underlying resource types:

| Resource | ARM type | API version |
|----------|----------|-------------|
| Foundry account | `Microsoft.CognitiveServices/accounts` (kind `AIServices`) | `2025-04-01-preview` |
| Foundry project | `…/accounts/projects` | `2025-04-01-preview` |
| Model deployment | `…/accounts/deployments` | `2024-10-01` (stable) |
| Account capability host | `…/accounts/capabilityHosts` (kind `Agents`) | `2025-04-01-preview` |
| Project capability host | `…/accounts/projects/capabilityHosts` (kind `Agents`) | `2025-04-01-preview` |

**Rationale**: the pattern module is Microsoft's recommended one-stop Foundry deployment and is
used in MS solution accelerators; it keeps our Bicep small and AVM-compliant.

**Alternatives considered**: hand-rolled resources from `foundry-samples` (kept as a reference/
fallback for the capability-host wiring); AVM **res** module `avm/res/cognitive-services/
account:0.15.0` alone (rejected: doesn't provision `accounts/projects` — tracked in
bicep-registry-modules #5319).

> Citations: `Azure/bicep-registry-modules:avm/ptn/ai-ml/ai-foundry/main.bicep` (v0.7);
> `microsoft-foundry/foundry-samples:.../40-basic-agent-setup/main.bicep`,
> `.../41-standard-agent-setup/modules-standard/add-project-capability-host.bicep`.

---

## D3. Identity, RBAC & keyless posture (public sector)

**Decisions**:
- **Managed identity** for the app; **no keys** in code or repo.
- App's identity gets the **`Foundry User`** role (`64702f94-c441-49e6-a78b-ef80e0188fee`) on
  the Foundry account. Do **not** use `Cognitive Services *` or `Azure AI Developer` roles for
  Foundry (the docs warn against it) — **except Voice Live**, which needs **both**
  `Cognitive Services User` **and** `Foundry User`.
- `disableLocalAuth`: target `true`. **Known platform limitation (mid-2026)**: the Agent Service
  capability host currently requires `disableLocalAuth: false`. We record this as an explicit,
  documented exception with **compensating controls** (private endpoints, network ACLs default-
  deny, Entra-only user-plane access, no keys distributed to clients) and a TODO to flip to
  `true` once the platform supports it.

**Rationale**: meets Constitution Principle VII (data stewardship, no secrets) as closely as the
platform currently allows, and is honest about the one unavoidable exception.

> Citations: `learn.microsoft.com/azure/ai-foundry/concepts/rbac-foundry`;
> `learn.microsoft.com/azure/ai-services/speech-service/voice-live-how-to`;
> `avm/ptn/ai-ml/ai-foundry/CHANGELOG.md` (disableLocalAuth/caphost note).

---

## D4. Region, data residency & networking

**Decision**: deploy to **Sweden Central** (the default), chosen for the **broadest Foundry /
Azure OpenAI model availability**. The region is parameterised with an allow-list of
Foundry-supported regions that also includes **UK South** (a supported UK-resident option);
**UK West is not supported** and is excluded. Support optional **private endpoints** + Private
DNS zones (`privatelink.cognitiveservices.azure.com`, `privatelink.openai.azure.com`,
`privatelink.services.ai.azure.com`) behind a parameter so the demo can run public while the
design stays production-honest.

**Residency trade-off (documented)**: this is a no-real-data POC, so Sweden Central is
acceptable and maximises model choice. A real UK-government deployment handling personal/tenant
data would revisit residency and likely pin **UK South**; the allow-list keeps that a
one-parameter change with no template edits.

> Citations: `learn.microsoft.com/azure/ai-foundry/reference/region-support` (Sweden Central and
> UK South both supported; UK West not listed);
> `microsoft-foundry/foundry-samples:.../10-private-network-basic`.

---

## D5. Voice Live

**Decision**: use the GA Voice Live API (`api-version 2026-04-10`) on the same Foundry resource,
WebSocket `wss://<resource>.services.ai.azure.com/voice-live/realtime`, keyless Bearer token
(scope `https://ai.azure.com/.default`). No separate resource needed beyond the Foundry account.

> Citations: `learn.microsoft.com/azure/ai-services/speech-service/voice-live[,-how-to]`.

---

## Open items to verify at deploy time

1. Confirm Voice Live regional availability for Sweden Central (and UK South) on the Speech
   regions page.
2. Watch for a platform fix allowing `disableLocalAuth: true` with capability hosts.
3. AVM ptn v0.7 imports `avm/res/cognitive-services/account:0.13.2` (behind 0.15) — re-check on
   each AVM bump.
