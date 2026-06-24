"""Live Foundry smoke tests for the coaching agent (US1/US2/US5).

Skipped unless ``FOUNDRY_PROJECT_ENDPOINT`` is set (and the running identity holds the Foundry
data-plane role). These hit the real model, so they are excluded from the offline suite. They
assert coaching quality on LIVE output via the existing eval harness.
"""

import os

import pytest

pytestmark = pytest.mark.skipif(
    not os.environ.get("FOUNDRY_PROJECT_ENDPOINT"),
    reason="requires a live Foundry project endpoint + data-plane role",
)


def _live_agent():
    from agent.coach_agent import CoachAgent
    from agent.foundry_client import FoundryLLMClient
    from signals.mock_provider import MockWorkIQProvider

    return CoachAgent(MockWorkIQProvider(), llm_client=FoundryLLMClient())


def test_live_turn_is_question_led_and_grounded():
    from agent.stance import Mood, Stance
    from eval.transcript_checks import evaluate_turn

    agent = _live_agent()
    sid = agent.start_session(stance=Stance.STRATEGIST, mood=Mood.OVERLOADED)["session_id"]
    out = agent.turn(
        session_id=sid,
        stance=Stance.STRATEGIST,
        mood=Mood.OVERLOADED,
        message="I'm drowning in meetings and can't think.",
    )
    q = evaluate_turn(out["reply"])
    assert q["has_question"], f"no question in reply: {out['reply']!r}"
    assert not q["metric_mentioned"], f"bare metric in reply: {out['reply']!r}"
    assert q["suggestion_count"] <= 1


def test_live_memory_and_stance_change_same_session():
    from agent.stance import Mood, Stance

    agent = _live_agent()
    sid = agent.start_session(stance=Stance.STRATEGIST, mood=Mood.OVERLOADED)["session_id"]
    t1 = agent.turn(
        session_id=sid, stance=Stance.STRATEGIST,
        mood=Mood.OVERLOADED, message="I keep missing my son's bedtime because of work.",
    )
    t2 = agent.turn(
        session_id=sid, stance=Stance.LISTENER,
        mood=Mood.OVERLOADED, message="What did I just tell you?",
    )
    assert t1["session_id"] == t2["session_id"]
    # The model should recall the earlier context from the shared conversation.
    assert "bedtime" in t2["reply"].lower() or "son" in t2["reply"].lower()
