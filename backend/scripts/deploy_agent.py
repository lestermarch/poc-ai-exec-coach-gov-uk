"""Register the single coaching agent as a versioned hosted agent in Foundry.

This is a **visibility / publish artifact** — it makes the agent appear in the Foundry portal and
provides a stable hosted definition. It is NOT the runtime path: ``/api/coach/turn`` uses the
in-process ``FoundryLLMClient`` so it can modulate the system prompt per turn (one agent, many
stances). Both derive their base identity from ``agent.stance.base_instructions()``.

Run (keyless; uses your Entra login or the app's managed identity):

    cd backend
    $env:FOUNDRY_PROJECT_ENDPOINT = "https://<account>.services.ai.azure.com/api/projects/<project>"
    python -m pip install -e ".[foundry]"
    python scripts/deploy_agent.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Make backend/src importable when run as a script.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

AGENT_NAME = "exec-coach"


def main() -> int:
    endpoint = os.environ.get("FOUNDRY_PROJECT_ENDPOINT")
    if not endpoint:
        print("FOUNDRY_PROJECT_ENDPOINT is not set.", file=sys.stderr)
        return 2
    model = os.environ.get("FOUNDRY_AGENT_MODEL", "gpt-4o")

    from azure.ai.projects import AIProjectClient
    from azure.ai.projects.models import PromptAgentDefinition

    from agent.stance import base_instructions
    from agent.workiq_tool import build_function_tool

    credential = _build_credential()
    project = AIProjectClient(endpoint=endpoint, credential=credential)

    definition = PromptAgentDefinition(
        model=model,
        instructions=base_instructions(),
        tools=[build_function_tool()],
    )
    agent = project.agents.create_version(
        agent_name=AGENT_NAME,
        definition=definition,
        description="Single executive coaching agent (POC) — coaches from Work-IQ signals.",
    )
    print(
        f"Registered agent: name={agent.name} "
        f"version={getattr(agent, 'version', '?')} id={getattr(agent, 'id', '?')}"
    )
    return 0


def _build_credential():
    """Keyless: managed identity in deployment (AZURE_CLIENT_ID), else DefaultAzureCredential."""
    client_id = os.environ.get("AZURE_CLIENT_ID")
    if client_id:
        from azure.identity import ManagedIdentityCredential

        return ManagedIdentityCredential(client_id=client_id)
    from azure.identity import DefaultAzureCredential

    return DefaultAzureCredential()


if __name__ == "__main__":
    raise SystemExit(main())
