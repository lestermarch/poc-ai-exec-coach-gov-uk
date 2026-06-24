"""Regression tests for LLM client selection (US3, FR-013/FR-015).

These verify the env-driven switch between the offline EchoLLMClient and the Foundry-backed
client — without installing Microsoft Agent Framework or touching the network. Importing the
Foundry wiring and constructing the client must not require the SDK (lazy imports).
"""

from agent.llm_client import EchoLLMClient


def test_offline_default_uses_echo(monkeypatch):
    monkeypatch.delenv("FOUNDRY_PROJECT_ENDPOINT", raising=False)
    from api.app import _build_llm_client

    assert isinstance(_build_llm_client(), EchoLLMClient)


def test_foundry_selected_when_configured(monkeypatch):
    monkeypatch.setenv("FOUNDRY_PROJECT_ENDPOINT", "https://example.services.ai.azure.com")
    from api.app import _build_llm_client
    from agent.foundry_client import FoundryLLMClient

    client = _build_llm_client()
    # Constructed lazily with no network and no SDK import required.
    assert isinstance(client, FoundryLLMClient)
    assert client.endpoint == "https://example.services.ai.azure.com"
    assert client._openai is None  # heavy SDK import deferred to first complete()
    assert client._conversations == {}  # no conversations created yet


def test_foundry_client_requires_endpoint(monkeypatch):
    monkeypatch.delenv("FOUNDRY_PROJECT_ENDPOINT", raising=False)
    from agent.foundry_client import FoundryLLMClient

    try:
        FoundryLLMClient(endpoint=None)
    except RuntimeError:
        return
    raise AssertionError("expected RuntimeError when endpoint is missing")
