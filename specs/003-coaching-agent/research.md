# Phase 0 Research — Coaching Agent Definition & Live Interfaces (003)

**Feature**: `003-coaching-agent` | **Date**: 2026-06-24

Grounded in a cited research pass against Microsoft Learn, `microsoft-foundry/foundry-samples`, and
`microsoft/agent-framework`. Resolves how to define/deploy the agent, do tools + memory on our
keyless basic setup, and stand up Voice Live.

---

## D1. Agent definition & deployment (SDK, not IaC)

**Decision**: Define the agent in code and deploy it via the **`azure-ai-projects`** SDK
(`project.agents.create_version()` with `PromptAgentDefinition`). There is **no ARM/Bicep resource
type** for agents — they are runtime objects (so 002 IaC correctly stops at account/project/model).
Deployment is a small idempotent script (`scripts/deploy_agent.py`) that creates/updates the
`exec-coach` agent version with model `gpt-4o`, base coaching instructions, and the Work-IQ
`FunctionTool` schema.

**Runtime**: use **`agent-framework`** (`agent-framework-foundry` v1.8.x, GA) for the run loop:
- `from agent_framework import Agent, tool`
- `from agent_framework.foundry import FoundryChatClient` (in-process agent over the Responses API),
  or `FoundryAgent` (connect to the deployed Prompt Agent by name+version).
- ❌ There is **no** `agent_framework.azure` module.

**Credential**: `ManagedIdentityCredential(client_id=<uami-client-id>)` or
`DefaultAzureCredential()` with `AZURE_CLIENT_ID` set. Keyless works because `disableLocalAuth=true`
only blocks key auth, not Entra tokens.

> Citations: `foundry-samples:samples/python/quickstart/create-agent/quickstart-create-agent.py`;
> `agent-framework:python/packages/foundry/agent_framework_foundry/__init__.py`;
> `learn.microsoft.com/azure/ai-foundry/agents/how-to/tools/function-calling`.

---

## D2. Memory / threads on our keyless basic setup (no BYO needed)

**Decision**: Use Foundry **platform-managed conversation threads** for per-user memory. Confirmed:
the **basic agent setup** (account + project + model, keyless — exactly what 002 deployed) provides
working agents **and** threads via platform-managed storage; **no BYO Cosmos/AI Search/Storage** is
required. Standard (BYO) setup only adds customer-owned storage of that state.

Pattern: one server-side conversation per user (`openai.conversations.create()` /
`FoundryAgent.create_conversation()`); store `user_id → conversation_id` in our existing
`memory.py`; resume by passing the conversation id. The standing commitment stays cached in
`memory.py` for cheap session-open follow-up.

> Citations: `learn.microsoft.com/azure/ai-foundry/agents/environment-setup` (Basic vs Standard);
> `foundry-samples:.../40-basic-agent-setup/main.bicep`; `agent-framework:python/packages/foundry/
> README.md` (conversation sessions).

---

## D3. Work-IQ as a function tool

**Decision**: Expose Work-IQ as a **function tool** (not file search). A `@tool`-decorated callable
`get_week_profile(user_id)` returns the mocked week profile as JSON, implemented by our existing
`WorkIQProvider` (mock now, real later). With `agent-framework` the framework auto-generates the
schema from the signature/docstring and runs the tool-call loop; for the deployed `PromptAgentDefinition`
we declare the equivalent `FunctionTool` schema.

**Rationale**: dynamic/always-fresh, low latency, no Storage/indexing, and it **preserves the
provider boundary** (`001` Principle VI / `003` FR-005). File search would be stale and overkill for
a small JSON fixture.

> Citations: `learn.microsoft.com/azure/ai-foundry/agents/how-to/tools/function-calling`;
> `agent-framework:python/samples/02-agents/providers/foundry/foundry_chat_client_with_function_tools.py`.

⚠️ Runs expire after ~10 minutes — submit tool outputs promptly.

---

## D4. Stance modulation on one deployed agent

**Decision**: Keep **one** deployed agent whose base instructions carry the coaching identity + the
four principles + a note that each turn supplies a STANCE, MOOD, and WEEK-SIGNAL context. Our
existing `stance.py` composes that per-turn context and we deliver it as a per-turn instruction/
preamble on the run. This preserves "one agent, many stances" (`001` Principle V) — stance never
forks the agent or the thread.

> Rationale: a hosted Prompt Agent has fixed `instructions`; per-turn stance/mood/signal is layered
> as run context, exactly mirroring the offline `compose_system_prompt()` design.

---

## D5. Voice Live (separate managed service)

**Decision**: Use the **managed Azure AI Voice Live** service via the **`azure-ai-voicelive`** SDK
(`>=1.2.0`). Key architectural fact: Voice Live is a **separate, fully-managed speech-to-speech
service** (STT+LLM+TTS bundled) — it is **not** a raw model deployment and does **not** drive the
Foundry Prompt Agent. The backend opens a Voice Live session (`voicelive.aio.connect`) against the
**account-root** endpoint with the managed identity, configures `RequestSession` (instructions,
voice, `ServerVad` turn detection, echo cancellation, noise reduction), and bridges audio to the
browser.

- Model: specified by name in the session (e.g. `gpt-realtime` / `gpt-realtime-1.5`) — managed
  service-side. **A model deployment is not required** for managed Voice Live.
- Our deployed `gpt-realtime` (002) supports the **raw Realtime WebSocket** path as an alternative;
  it is harmless to keep and gives flexibility, but the **managed Voice Live SDK is the primary
  approach** for the PoC.
- Voice turn rules map to `ServerVad` (silence_duration_ms) + barge-in; coaching identity passed via
  `RequestSession(instructions=...)`; Work-IQ can be wired via Voice Live's own function-calling.
- **RBAC nuance**: Voice Live's realtime API is exposed at the **account host**, so the identity
  needs the data-plane role at **account scope** (002 assigns it at account scope ✓), plus
  `Cognitive Services User`.
- Region: Sweden Central supports both Voice Live and raw Realtime.

> Citations: `learn.microsoft.com/azure/ai-services/speech-service/voice-live[,-how-to]`;
> `learn.microsoft.com/azure/ai-services/speech-service/regions?tabs=voice-live`;
> `foundry-samples:samples/python/hosted-agents/bring-your-own/invocations_ws/hello-world/`
> (`main.py`, `requirements.txt`, `README.md`).

---

## D6. Packages & a bug to fix

- `azure-ai-projects>=2.2.0` (the `create_version()` / `PromptAgentDefinition` API; the pre-2.0
  hub-based `AgentsClient.create_agent()` is different — do not use).
- `agent-framework-foundry==1.8.x` (imports `Agent`, `tool`, `FoundryChatClient`, `FoundryAgent`).
- `azure-ai-voicelive[aiohttp]>=1.2.0`.
- `azure-identity>=1.17`.

**Bug found**: our current `backend/src/agent/foundry_client.py` imports `ChatAgent` from
`agent_framework` — the correct class is **`Agent`**. Fix during implementation.

---

## Open items to verify at run time

1. Exact per-turn instruction-augmentation mechanism for the deployed Prompt Agent vs in-process
   `FoundryChatClient` (decide which gives cleaner stance modulation during implementation).
2. Confirm `gpt-realtime-1.5` deployability if chosen for raw realtime (we deployed `gpt-realtime`).
3. Local verification requires granting the developer's own user the account data-plane role (the
   role is currently on the managed identity only).
