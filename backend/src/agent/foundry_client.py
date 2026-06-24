"""Foundry-backed LLM client via Microsoft Agent Framework (deployment seam).

This wires the single coaching agent to **Azure AI Foundry** using **Microsoft Agent Framework**
(`agent_framework.foundry.FoundryChatClient`) with a managed-identity credential. It honours the
single-agent contract: one agent definition, one persistent ``thread_id`` per user (passed in by
the caller from ``memory.py``).

Design rules:
- **Lazy imports** — importing this module never requires the ``agent-framework`` /
  ``azure-identity`` packages or a live Foundry environment. The heavy imports happen on first
  ``complete()`` call. This keeps the offline test suite runnable (FR-015).
- **No keys** — authentication is via managed identity only (Constitution VII).

Configuration (environment):
- ``FOUNDRY_PROJECT_ENDPOINT`` — the Foundry project endpoint.
- ``FOUNDRY_AGENT_MODEL`` — model/deployment name (default ``gpt-4o``).
- ``AZURE_CLIENT_ID`` — optional, the user-assigned managed identity client id.
"""

from __future__ import annotations

import asyncio
import os

# Stable identity for the product's single agent (mirrors coach_agent.AGENT_ID).
_AGENT_NAME = "ExecCoachAgent"


class FoundryLLMClient:
    """Runs the one coaching agent against Foundry via Microsoft Agent Framework.

    Construction is cheap and import-free: it only validates/stores configuration. The Agent
    Framework client and credential are created lazily on first use so that simply selecting
    this client (when Foundry env is present) does not require the SDK to be installed.
    """

    def __init__(
        self,
        endpoint: str | None = None,
        model: str | None = None,
        managed_identity_client_id: str | None = None,
    ) -> None:
        self.endpoint = endpoint or os.environ.get("FOUNDRY_PROJECT_ENDPOINT")
        self.model = model or os.environ.get("FOUNDRY_AGENT_MODEL", "gpt-4o")
        self.managed_identity_client_id = managed_identity_client_id or os.environ.get(
            "AZURE_CLIENT_ID"
        )
        if not self.endpoint:
            raise RuntimeError(
                "FOUNDRY_PROJECT_ENDPOINT is not set. Use EchoLLMClient for offline demos."
            )
        self._agent = None  # built lazily

    def _build_credential(self):
        # Managed identity only — never keys (Constitution VII).
        from azure.identity import ManagedIdentityCredential

        if self.managed_identity_client_id:
            return ManagedIdentityCredential(client_id=self.managed_identity_client_id)
        return ManagedIdentityCredential()

    def _ensure_agent(self):
        """Create and cache the single Agent Framework agent on first use."""
        if self._agent is not None:
            return self._agent
        from agent_framework import ChatAgent
        from agent_framework.foundry import FoundryChatClient

        chat_client = FoundryChatClient(
            project_endpoint=self.endpoint,
            model=self.model,
            credential=self._build_credential(),
        )
        # ONE agent definition, reused for every user/turn (Constitution Principle V).
        self._agent = ChatAgent(chat_client=chat_client, name=_AGENT_NAME)
        return self._agent

    def complete(self, system_prompt: str, messages: list[dict], *, thread_id: str) -> str:
        """Run one turn on the per-user Foundry thread and return the assistant text.

        ``thread_id`` is the caller's stable per-user thread (from ``memory.py``), so Foundry
        persists conversation history per user across turns and modalities (FR-014).
        """
        agent = self._ensure_agent()
        user_text = messages[-1]["content"] if messages else ""

        async def _run() -> str:
            # Agent Framework runs are async; bridge to our sync LLMClient protocol.
            result = await agent.run(
                user_text,
                instructions=system_prompt,
                thread_id=thread_id,
            )
            # ``result`` exposes the assistant text; tolerate minor API shape differences.
            return getattr(result, "text", None) or str(result)

        return asyncio.run(_run())
