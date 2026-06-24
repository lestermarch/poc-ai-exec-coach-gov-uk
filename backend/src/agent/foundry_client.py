"""Foundry-backed LLM client (deployment seam) — verified against the live Responses API.

Wires the single coaching agent to **Azure AI Foundry** using `azure-ai-projects`
(`AIProjectClient.get_openai_client()`) and the **Responses API**. This path was chosen because
it cleanly supports the product's design:

- **Per-turn system-prompt modulation** via ``responses.create(instructions=...)`` — the caller
  (``coach_agent``) composes ``base + stance + mood + signal`` each turn and passes it through the
  ``complete(system_prompt, messages, thread_id)`` seam. One agent, many stances (Principle V).
- **Per-user memory** via a server-side ``conversation`` per user; the stable per-user
  ``thread_id`` (from ``memory.py``) maps to a Foundry ``conversation_id`` owned here.

Design rules:
- **Lazy imports** — importing this module never requires `azure-ai-projects` / `azure-identity`
  or a live environment; the SDK loads on first ``complete()`` (keeps the offline suite runnable).
- **No keys** — managed identity / Entra tokens only (Constitution VII). No key fallback.

Configuration (environment):
- ``FOUNDRY_PROJECT_ENDPOINT`` — the Foundry project endpoint.
- ``FOUNDRY_AGENT_MODEL`` — model/deployment name (default ``gpt-4o``).
- ``AZURE_CLIENT_ID`` — optional, the user-assigned managed identity client id (production).
"""

from __future__ import annotations

import os

# Stable identity for the product's single agent (mirrors coach_agent.AGENT_ID).
AGENT_NAME = "exec-coach"


class FoundryLLMClient:
    """Runs the one coaching agent against Foundry via the Responses API.

    Construction is cheap and import-free: it only validates/stores configuration. The OpenAI
    client and credential are created lazily on first use, so selecting this client (when Foundry
    env is present) does not require the SDK to be installed.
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
        self._openai = None  # lazily built OpenAI client
        # Per-user stable thread_id -> Foundry conversation_id (memory). Server-side only.
        self._conversations: dict[str, str] = {}

    def _build_credential(self):
        """Managed identity in production (AZURE_CLIENT_ID); DefaultAzureCredential locally.

        Both are keyless (Entra tokens). There is no key fallback (Constitution VII).
        """
        if self.managed_identity_client_id:
            from azure.identity import ManagedIdentityCredential

            return ManagedIdentityCredential(client_id=self.managed_identity_client_id)
        from azure.identity import DefaultAzureCredential

        return DefaultAzureCredential()

    def _ensure_openai(self):
        if self._openai is None:
            from azure.ai.projects import AIProjectClient

            project = AIProjectClient(endpoint=self.endpoint, credential=self._build_credential())
            self._openai = project.get_openai_client()
        return self._openai

    def _conversation_for(self, thread_id: str) -> str:
        """Return (creating once) the Foundry conversation id for a user's stable thread."""
        cid = self._conversations.get(thread_id)
        if cid is None:
            cid = self._ensure_openai().conversations.create().id
            self._conversations[thread_id] = cid
        return cid

    def complete(self, system_prompt: str, messages: list[dict], *, thread_id: str) -> str:
        """Run one coaching turn and return the assistant text.

        ``system_prompt`` is the fully composed per-turn instruction (base + stance + mood +
        signal). ``thread_id`` is the caller's stable per-user handle; it maps to a server-side
        conversation so Foundry persists per-user memory across turns and modalities (FR-007).
        """
        oai = self._ensure_openai()
        conversation_id = self._conversation_for(thread_id)
        user_text = messages[-1]["content"] if messages else ""
        response = oai.responses.create(
            model=self.model,
            instructions=system_prompt,
            input=user_text,
            conversation=conversation_id,
        )
        return response.output_text

    def reset_conversation(self, thread_id: str) -> None:
        """Drop the cached conversation for a user's thread (used by memory reset)."""
        self._conversations.pop(thread_id, None)
