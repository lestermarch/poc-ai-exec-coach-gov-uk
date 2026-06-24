"""Foundry-backed LLM client (deployment seam).

This is where the single coaching agent is wired to **Microsoft Foundry Agent Service**. It is
intentionally lazy: importing this module must not require Foundry to be present. Construct
``FoundryLLMClient`` only when ``WORKIQ_PROVIDER``-style configuration indicates a live
environment. Until the Foundry SDK is wired, instantiating it raises a clear error so callers
fall back to the offline ``EchoLLMClient``.

Implementation notes for whoever wires this:
- Use one Foundry agent (``AGENT_ID``) created/looked up once; do NOT create per-stance agents.
- Map ``thread_id`` to a Foundry Agent Service thread so memory persists per user.
- Pass ``system_prompt`` as the run/instructions for the turn.
"""

from __future__ import annotations

import os


class FoundryLLMClient:
    def __init__(self, endpoint: str | None = None, model: str | None = None) -> None:
        self.endpoint = endpoint or os.environ.get("FOUNDRY_PROJECT_ENDPOINT")
        self.model = model or os.environ.get("FOUNDRY_AGENT_MODEL", "gpt-4o")
        if not self.endpoint:
            raise RuntimeError(
                "FOUNDRY_PROJECT_ENDPOINT is not set. Use EchoLLMClient for offline demos, "
                "or configure Foundry and implement the SDK call in FoundryLLMClient.complete()."
            )

    def complete(self, system_prompt: str, messages: list[dict], *, thread_id: str) -> str:  # pragma: no cover - requires live Foundry
        raise NotImplementedError(
            "Wire this to Foundry Agent Service: reuse the single agent, run against the "
            "per-user thread, and return the assistant message text."
        )
