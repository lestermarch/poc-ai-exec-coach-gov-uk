"""Unit tests for the Work-IQ function tool (US3, FR-004/006)."""

import json

from agent.workiq_tool import (
    TOOL_NAME,
    TOOL_PARAMETERS,
    get_week_profile_json,
)
from signals.mock_provider import MockWorkIQProvider


def test_tool_returns_profile_json():
    out = json.loads(get_week_profile_json(MockWorkIQProvider(), "demo-user-1"))
    assert out["available"] is True
    assert out["meeting_count"] == 38
    assert "time_balance" in out


def test_tool_no_data_path():
    provider = MockWorkIQProvider(none_user_ids={"nobody"})
    out = json.loads(get_week_profile_json(provider, "nobody"))
    assert out == {"available": False}


def test_tool_rejects_bad_user_id():
    for bad in ("", None):
        try:
            get_week_profile_json(MockWorkIQProvider(), bad)  # type: ignore[arg-type]
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for user_id={bad!r}")


def test_tool_schema_shape():
    assert TOOL_NAME == "get_week_profile"
    assert TOOL_PARAMETERS["required"] == ["user_id"]
    assert TOOL_PARAMETERS["additionalProperties"] is False
