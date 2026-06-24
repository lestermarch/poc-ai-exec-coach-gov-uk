# Implementation Plan: Coaching Agent — Definition, Tooling & Live Interfaces (003)

**Branch**: `003-coaching-agent` | **Date**: 2026-06-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/003-coaching-agent/spec.md`

## Summary

Realise the single coaching agent on the live Foundry platform (002). The **canonical runtime** is
an in-process `agent-framework` agent over `FoundryChatClient`, which preserves the existing
full per-turn system-prompt modulation (`base + stance + mood + signal`) and the
`LLMClient.complete(system_prompt, messages, thread_id)` seam. Work-IQ signals are grounded
**deterministically every turn** (the backend calls `WorkIQProvider` and injects shaped signal
context into the per-turn instructions); a Work-IQ **function tool** is also exposed as
architecture-proof/extensibility but is not relied upon for grounding. Per-user **memory** uses
platform-managed Foundry conversation threads (no BYO storage), with local `memory.py` owning
structured state (`conversation_id`, standing commitment, stance history). A `deploy_agent.py`
script **registers** a versioned hosted agent in Foundry for portal visibility (not the runtime
path). **Voice Live** is added as a modality adapter that reuses the same instruction composition,
Work-IQ fetch, and `MemoryStore` — a separate transport, the same coaching policy. Offline mode
(001) keeps working; live output is checked with the existing eval harness.

## Design decisions (post-critique)

A rubber-duck review tightened five things; these are now binding for implementation:

1. **One live text path.** Canonical runtime = in-process `FoundryChatClient`/`Agent` with full
   per-turn instructions. The deployed (hosted) Prompt Agent is a **visibility/publish artifact
   only** (built from the same base instructions), never a second runtime used by
   `/api/coach/turn`.
2. **Deterministic Work-IQ grounding.** Backend fetches the week profile via `WorkIQProvider` every
   turn and injects it into the system prompt (guarantees Principle I). The function tool is
   secondary/extensibility, with backend-supplied `user_id`, arg validation, a timeout, bounded
   iterations, and graceful no-signal fallback.
3. **Voice Live = same policy, separate transport.** Reuse `compose_system_prompt(..., voice=True)`,
   the same deterministic Work-IQ fetch, and the same `MemoryStore` commitment state. No second
   coach.
4. **Live quality gates.** Live smoke runs `evaluate_turn()` / `check_transcript()` on agent output
   (no bare metric, has question, ≤1 suggestion). Add minimal per-session question/topic counters so
   Principle II is checkable live (the offline `evaluate_turn` defaults topic count to 99).
5. **Keyless live testing, made explicit.** The data-plane role is on the user-assigned managed
   identity. For local verification, grant the **developer principal** the same account data-plane
   role (Entra token via `az login` — still keyless, no keys). The app in deployment runs under the
   UAMI. No key fallback anywhere; a missing token fails clearly.

## Technical Context

**Language/Version**: Python 3.12.

**Primary Dependencies** (new, optional extras — not needed offline):
`azure-ai-projects>=2.2.0`, `agent-framework-foundry>=1.8,<2`, `azure-ai-voicelive[aiohttp]>=1.2`,
`azure-identity>=1.17`. Existing: FastAPI BFF.

**Storage**: Foundry platform-managed conversation threads (memory). Local `memory.py` owns
structured app state (`conversation_id`, standing commitment, stance history) and is the **sole
source of truth for commitments** — the model transcript is never trusted for commitment state.
In-memory store is not restart-durable (acceptable for the demo; documented).

**Testing**: `pytest`. New offline tests: Work-IQ tool function (deterministic), client/agent
selection, lazy-import safety, two-user isolation. Live agent + Voice Live are operator-run
(skipped without env) and include eval-harness assertions.

**Target Platform**: Azure AI Foundry (Sweden Central, from 002); app runs under a user-assigned
managed identity.

**Project Type**: Backend runtime + a small register/deploy script; reuses the FastAPI BFF.

**Constraints**: managed identity, no keys; one agent (stance per-turn); provider boundary
preserved; deterministic signal grounding; lazy imports; conversation/thread ids derived
server-side only (never from the client); tool outputs submitted within the run window.

**Scale/Scope**: One agent, one demo user (or a small set), gpt-4o + gpt-realtime (002).

## Constitution Check

| # | Principle | Compliance |
|---|-----------|------------|
| I | Reflection over reporting | Deterministic per-turn signal injection + instruction rule; live eval gate rejects bare metrics. |
| II | Coaching over recommendations | Per-session question/topic counters feed the live eval (≤1 suggestion, advice only after ≥2 questions). |
| III | Questions over answers | Base instructions + live eval `has_question`. |
| IV | Behaviour change | Per-user thread + commitment in `memory.py` (sole source); next-session follow-up. |
| V | One agent, many stances | Exactly one runtime agent; stance/mood per-turn; hosted agent is a publish artifact, not a second runtime. |
| VI | Provider boundary | Work-IQ via `WorkIQProvider` (deterministic fetch + optional tool); mock→real one-class swap. |
| VII | Data stewardship | Managed identity, no keys; server-side ids only; per-user isolation; synthetic data; reset path. |

**Result**: PASS.

## Project Structure (repository root)

```text
backend/
├── src/
│   ├── agent/
│   │   ├── foundry_client.py     # FIX ChatAgent→Agent; FoundryChatClient + per-turn system prompt
│   │   ├── workiq_tool.py        # (new) @tool get_week_profile(user_id) over WorkIQProvider (secondary)
│   │   ├── coach_agent.py        # reuse: deterministic Work-IQ fetch + compose_system_prompt per turn
│   │   ├── stance.py             # reuse: base+stance+mood+signal (+voice) composition
│   │   └── memory.py             # reuse + map user_id→conversation_id; commitments = source of truth
│   ├── voice/
│   │   └── voice_live.py         # (new) azure-ai-voicelive adapter; reuses compose+Work-IQ+memory
│   └── api/
│       └── app.py                # add voice session endpoints; chat already wired; server-side ids only
├── scripts/
│   └── deploy_agent.py           # (new) register hosted agent version (visibility/publish only)
└── tests/
    ├── unit/                     # workiq_tool, client selection, lazy-import, two-user isolation
    └── integration/              # operator-run live smoke w/ eval gates (skipped without env)
```

**Structure Decision**: Extend the existing backend; lazy imports keep the offline suite green. The
register script is the "agent deployed" artifact; the runtime is the in-process client.

## Phase 1 — Deliverables

1. **Work-IQ tool** (`workiq_tool.py`): `@tool get_week_profile(user_id)` → JSON via `WorkIQProvider`;
   backend-supplied `user_id`, timeout, graceful empty. (Secondary to deterministic injection.)
2. **Runtime fix + grounding** (`foundry_client.py`, `coach_agent.py`): `Agent` (not `ChatAgent`);
   deterministic Work-IQ fetch + `compose_system_prompt` per turn; map `user_id→conversation_id`;
   per-session question/topic counters for live eval.
3. **Register script** (`scripts/deploy_agent.py`): idempotent `create_version("exec-coach", PromptAgentDefinition(model, base_instructions, tools=[FunctionTool(...)]))`; visibility only.
4. **Voice Live** (`voice_live.py` + endpoint): managed `azure-ai-voicelive` session reusing
   `compose_system_prompt(voice=True)` + deterministic Work-IQ + `MemoryStore`; `ServerVad`, barge-in,
   max-duration/idle timeout, explicit close, cleanup on disconnect.
5. **Live quality gates**: smoke tests run `evaluate_turn`/`check_transcript` on live output.
6. **Packaging**: optional `foundry`/`voice` extras; keep lazy imports. Update quickstart + `.env`.

## Implementation strategy (for `/speckit.tasks`)

1. Work-IQ tool + deterministic-injection wiring + offline tests (no cloud).
2. Fix `foundry_client.py`; per-turn composition; client-selection + isolation tests.
3. Register script; operator runs it live (dev principal granted the account role).
4. Live chat smoke w/ eval gates; two-user isolation live check.
5. Voice Live adapter + endpoint + session-safety; establishment check.
6. Docs (quickstart, role-grant steps) + secret-scan.

## Risks & mitigations

- **Stance authority on a fixed-instruction hosted agent** → runtime uses in-process client with full
  per-turn system prompt; hosted agent is publish-only.
- **Model skips the tool / restates metrics** → deterministic injection is the grounding mechanism;
  tool is secondary.
- **Local live test blocked by RBAC** → grant the dev principal the account data-plane role (keyless);
  app uses UAMI; no key fallback.
- **Voice divergence** → shared composition + Work-IQ + memory; only transport differs.
- **Memory drift / restart** → local store owns commitments; in-memory non-durable is documented; add
  light persistence only if cross-restart follow-up is demoed.
- **Run timeout / tool errors** → local fast tool, bounded iterations, timeout, graceful fallback,
  clear auth error.
- **Voice cost/quota** → max session duration, idle timeout, explicit close, disconnect cleanup.

## Complexity Tracking

> No constitution violations. Table intentionally empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|--------------------------------------|
| — | — | — |
