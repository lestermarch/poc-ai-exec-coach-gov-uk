"""Work-IQ as an agent function tool (Constitution Principle VI).

The canonical grounding path is **deterministic per-turn injection** (``coach_agent`` fetches the
week profile via ``WorkIQProvider`` and ``compose_system_prompt`` injects it). This module exposes
the SAME provider boundary as a **function tool** for (a) the deployed hosted agent definition and
(b) future extensibility. It is import-light: no ``agent-framework`` dependency here, so the
offline suite is unaffected.

The tool name/description/schema are the single source of truth used by ``scripts/deploy_agent.py``
when it registers the hosted agent.
"""

from __future__ import annotations

import json

from signals.provider import WorkIQProvider

TOOL_NAME = "get_week_profile"
TOOL_DESCRIPTION = (
    "Return the user's Work-IQ weekly profile (meetings, focus, collaboration signals) so the "
    "coach can reason from it. Always reflect signals back as questions; never report bare metrics."
)

# JSON schema for the function tool's parameters (OpenAI / Foundry FunctionTool format).
TOOL_PARAMETERS = {
    "type": "object",
    "properties": {
        "user_id": {"type": "string", "description": "The user's identifier."},
    },
    "required": ["user_id"],
    "additionalProperties": False,
}


def get_week_profile_json(provider: WorkIQProvider, user_id: str) -> str:
    """Execute the tool: fetch the week profile via the provider and return it as JSON.

    Returns a JSON object. When no signals are available, returns an explicit marker so the
    model degrades gracefully (FR-006) rather than inventing metrics.
    """
    if not user_id or not isinstance(user_id, str):
        raise ValueError("user_id must be a non-empty string")
    profile = provider.get_week_profile(user_id)
    if profile is None:
        return json.dumps({"available": False})
    return json.dumps(
        {
            "available": True,
            "meeting_count": profile.meeting_count,
            "meeting_fragmentation": profile.meeting_fragmentation,
            "focus_blocks_60min_plus": profile.focus_blocks_60min_plus,
            "time_balance": profile.time_balance,
            "recurring_attendees": profile.recurring_attendees,
            "after_hours_load": profile.after_hours_load,
            "accepted_vs_declined_ratio": profile.accepted_vs_declined_ratio,
        }
    )


def build_function_tool():
    """Build the azure-ai-projects ``FunctionTool`` for the deployed agent (lazy import)."""
    from azure.ai.projects.models import FunctionTool

    return FunctionTool(
        name=TOOL_NAME,
        description=TOOL_DESCRIPTION,
        parameters=TOOL_PARAMETERS,
        strict=True,
    )
