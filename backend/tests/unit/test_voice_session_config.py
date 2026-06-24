"""Unit tests for the Voice Live session config builders (US4) — no SDK/network needed."""

from agent.stance import Mood, Stance
from signals.mock_provider import MockWorkIQProvider
from voice.voice_live import (
    VOICE_IDLE_TIMEOUT_SECONDS,
    VOICE_MAX_SESSION_SECONDS,
    RolePlaySpec,
    build_voice_instructions,
    voice_session_config,
)

PROFILE = MockWorkIQProvider().get_week_profile("demo-user-1")


def test_counterpart_instructions_reuse_voice_policy_and_signals():
    instr = build_voice_instructions(
        Stance.STRATEGIST, Mood.OVERLOADED,
        week_profile=PROFILE, phase="counterpart",
        roleplay=RolePlaySpec(counterpart="a sceptical stakeholder"),
    )
    # Shared coaching policy (base + voice layer) is present.
    assert "REFLECTION OVER REPORTING" in instr
    assert "VOICE MODE" in instr
    # Role-play framing + the counterpart + signal grounding.
    assert "ROLE-PLAY" in instr
    assert "sceptical stakeholder" in instr
    assert "SIGNAL CONTEXT" in instr


def test_debrief_returns_to_coach():
    instr = build_voice_instructions(
        Stance.LISTENER, Mood.BALANCED, week_profile=PROFILE, phase="debrief"
    )
    assert "DEBRIEF" in instr
    assert "VOICE MODE" in instr
    assert "ROLE-PLAY" not in instr


def test_no_signal_path():
    instr = build_voice_instructions(
        Stance.STOIC, Mood.ISOLATED, week_profile=None, phase="debrief"
    )
    assert "No workplace signals are available" in instr


def test_session_config_sets_vad_and_safety_limits():
    cfg = voice_session_config("hello")
    assert cfg["turn_detection"]["type"] == "server_vad"
    assert cfg["turn_detection"]["silence_duration_ms"] >= 500  # tolerate silence
    assert cfg["max_session_seconds"] == VOICE_MAX_SESSION_SECONDS
    assert cfg["idle_timeout_seconds"] == VOICE_IDLE_TIMEOUT_SECONDS
