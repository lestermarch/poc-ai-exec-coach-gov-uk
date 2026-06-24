"""LLM client boundary.

Abstracts the underlying model call so the single coaching agent can run against Microsoft
Foundry Agent Service in deployment and against a deterministic fake in tests — without the
agent code depending on a live Foundry environment.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class LLMClient(Protocol):
    def complete(self, system_prompt: str, messages: list[dict], *, thread_id: str) -> str:
        """Return the assistant reply for ``messages`` under ``system_prompt``."""
        ...


class EchoLLMClient(LLMClient):
    """Deterministic stand-in used for tests and offline demos.

    It does not reason; it returns a fixed coaching-shaped reply that always ends in a
    question, so the surrounding orchestration and eval harness can be exercised without a
    live model. Replace with a Foundry-backed client in deployment.
    """

    def __init__(self, reply: str | None = None) -> None:
        self._reply = reply

    def complete(self, system_prompt: str, messages: list[dict], *, thread_id: str) -> str:
        if self._reply is not None:
            return self._reply
        if "WRAP-UP" in system_prompt:
            return "Decline one recurring meeting this week and protect that hour for focus."
        return "Thanks for sharing that. What feels most important to you about it right now?"
