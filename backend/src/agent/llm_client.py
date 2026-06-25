"""LLM client boundary.

Abstracts the underlying model call so the single coaching agent can run against Microsoft
Foundry in deployment and against a deterministic fake in tests — without the agent code depending
on a live Foundry environment.

The client is **stateless** with respect to conversations: the caller (the store/session layer)
owns the per-session ``conversation_id`` and passes it in. This avoids any durable identity living
in process memory (feature 006).
"""

from __future__ import annotations

import uuid
from typing import Protocol, runtime_checkable


@runtime_checkable
class LLMClient(Protocol):
    def create_conversation(self) -> str:
        """Create a new persistent conversation and return its id (memory handle)."""
        ...

    def complete(self, system_prompt: str, messages: list[dict], *, conversation_id: str | None) -> str:
        """Return the assistant reply for ``messages`` under ``system_prompt``.

        ``conversation_id`` is the per-session memory handle owned by the store.
        """
        ...


class EchoLLMClient(LLMClient):
    """Deterministic stand-in used for tests and offline demos.

    It does not reason; it returns a fixed coaching-shaped reply that always ends in a
    question, so the surrounding orchestration and eval harness can be exercised without a
    live model. Replace with a Foundry-backed client in deployment.
    """

    def __init__(self, reply: str | None = None) -> None:
        self._reply = reply

    def create_conversation(self) -> str:
        return f"echo-conv-{uuid.uuid4().hex[:12]}"

    def complete(self, system_prompt: str, messages: list[dict], *, conversation_id: str | None) -> str:
        if self._reply is not None:
            return self._reply
        if "WRAP-UP" in system_prompt:
            return "Decline one recurring meeting this week and protect that hour for focus."
        if "SUMMARISE" in system_prompt:
            return "You reflected on a demanding, meeting-heavy week and where to protect time to think."
        if "THEMES" in system_prompt:
            return "Workload\nFocus time\nBoundaries"
        return "Thanks for sharing that. What feels most important to you about it right now?"
