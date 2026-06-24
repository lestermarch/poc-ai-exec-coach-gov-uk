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

**Decision (revised after live deployment)**: Provision **hand-authored, keyless** Foundry core
resources (account + project + model deployment). We initially used the AVM **pattern** module
`avm/ptn/ai-ml/ai-foundry:0.7.0`, but its standard-agent-setup creates BYO resource
*connections that list account keys*, which **fails on a subscription that enforces keyless auth**
(`disableLocalAuth=true` via Azure Policy) — observed live as
`"Failed to list key. disableLocalAuth is set to be true"`. The simpler hand-authored path aligns
with the enforced security posture and is sufficient for the PoC. Resource types/versions (from
`microsoft-foundry/foundry-samples:40-basic-agent-setup`):

| Resource | ARM type | API version |
|----------|----------|-------------|
| Foundry account | `Microsoft.CognitiveServices/accounts` (kind `AIServices`) | `2025-04-01-preview` |
| Foundry project | `…/accounts/projects` | `2025-04-01-preview` |
| Model deployment | `…/accounts/deployments` | `2024-10-01` (stable) |

**Rationale**: keep the PoC simple and keyless. BYO Agent Service capability hosts (Cosmos-backed
threads, AI Search) are deferred — they require either a policy exemption or a managed (non-BYO)
capability host, and Agent Framework can persist per-user threads via the project without them for
the demo.

**Alternatives considered**: AVM pattern module `avm/ptn/ai-ml/ai-foundry:0.7.0` (rejected for this
subscription: key-listing incompatible with enforced keyless — see above; still a good choice in a
subscription that permits local auth); AVM **res** module `avm/res/cognitive-services/
account:0.15.0` alone (doesn't provision `accounts/projects` — bicep-registry-modules #5319).

> **Live deployment (verified 2026-06-24, sub ME-MngEnvMCAP580954-lestermarch-1)**: account
> `aiexeccoachyeppgw` (`disableLocalAuth: true`), project `execcoach-proj`, gpt-4o — all
> `Succeeded`; user-assigned identity granted data-plane + Cognitive Services User roles.

> Citations: `Azure/bicep-registry-modules:avm/ptn/ai-ml/ai-foundry/main.bicep` (v0.7);
> `microsoft-foundry/foundry-samples:.../40-basic-agent-setup/main.bicep`,
> `.../41-standard-agent-setup/modules-standard/add-project-capability-host.bicep`.

---

## D3. Identity, RBAC & keyless posture (public sector)

**Decisions**:
- **Managed identity** for the app; **no keys** in code or repo.
- App's identity gets the Foundry data-plane role (`64702f94-c441-49e6-a78b-ef80e0188fee`). This
  GUID is being renamed to **`Foundry User`** but still surfaces as **`Azure AI Developer`** in
  some tenants (observed in the deployment subscription) — same GUID, same access. Voice Live
  **also** needs `Cognitive Services User`.
- `disableLocalAuth`: **`true` (fully keyless)** — confirmed working in the live deployment. The
  subscription **enforces** this via Azure Policy, which is also why the BYO-capability-host /
  key-listing AVM path was abandoned (D2). The earlier "must be false for Agent Service" exception
  no longer applies because we do **not** provision BYO capability hosts in the PoC.

**Rationale**: fully satisfies Constitution Principle VII (no secrets) and matches the
subscription's enforced posture — no exception needed.

> Citations: `learn.microsoft.com/azure/ai-foundry/concepts/rbac-foundry`;
> `learn.microsoft.com/azure/ai-services/speech-service/voice-live-how-to`.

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
