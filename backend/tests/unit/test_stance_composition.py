"""Unit tests for stance/mood/voice/signal prompt composition (Principle V)."""

from agent.stance import (
    AFFORDANCE_TO_STANCE,
    Mood,
    Stance,
    compose_system_prompt,
    suggest_stance_shift,
)
from signals.provider import WeekProfile

PROFILE = WeekProfile(
    meeting_count=38,
    meeting_fragmentation=0.72,
    focus_blocks_60min_plus=2,
    time_balance={"meetings": 0.78, "focus": 0.14, "admin": 0.08},
    recurring_attendees=["A", "B"],
    after_hours_load=0.31,
    accepted_vs_declined_ratio=0.93,
)

BASE_MARKER = "REFLECTION OVER REPORTING"


def test_base_rules_invariant_across_all_stances():
    for stance in Stance:
        prompt = compose_system_prompt(stance, Mood.BALANCED, week_profile=PROFILE)
        assert BASE_MARKER in prompt, f"base rules missing for {stance}"


def test_coaching_arc_layer_present_for_all_stances():
    # The Reflect -> Co-create -> Recommend arc (constitution v1.2.0) applies to every stance.
    for stance in Stance:
        prompt = compose_system_prompt(stance, Mood.BALANCED, week_profile=PROFILE)
        assert "COACHING ARC" in prompt, f"arc layer missing for {stance}"
        assert "CO-CREATE" in prompt
        assert "EXPLORE" in prompt and "ACT" in prompt


def test_stance_layer_present():
    assert "STRATEGIST" in compose_system_prompt(Stance.STRATEGIST, Mood.BALANCED)
    assert "LISTENER" in compose_system_prompt(Stance.LISTENER, Mood.BALANCED)


def test_mood_layer_present():
    assert "OVERLOADED" in compose_system_prompt(Stance.STOIC, Mood.OVERLOADED)


def test_voice_layer_only_when_voice():
    text_prompt = compose_system_prompt(Stance.MENTOR, Mood.BALANCED)
    voice_prompt = compose_system_prompt(Stance.MENTOR, Mood.BALANCED, voice=True)
    assert "VOICE MODE" not in text_prompt
    assert "VOICE MODE" in voice_prompt


def test_no_signal_path_is_valid():
    prompt = compose_system_prompt(Stance.STOIC, Mood.BALANCED, week_profile=None)
    assert "No workplace signals are available" in prompt
    assert BASE_MARKER in prompt


def test_opened_hook_context_included():
    prompt = compose_system_prompt(
        Stance.STRATEGIST, Mood.BALANCED, week_profile=PROFILE, opened_hook="meetings"
    )
    assert "meetings" in prompt


def test_affordance_mapping():
    assert AFFORDANCE_TO_STANCE["challenge_me"] is Stance.STRATEGIST
    assert AFFORDANCE_TO_STANCE["just_listen"] is Stance.LISTENER
    assert AFFORDANCE_TO_STANCE["help_me_think"] is Stance.MENTOR
    assert AFFORDANCE_TO_STANCE["steady_me"] is Stance.STOIC


def test_stance_shift_suggested_on_distress():
    assert suggest_stance_shift(Stance.STRATEGIST, "I am completely overwhelmed") is Stance.LISTENER
    assert suggest_stance_shift(Stance.LISTENER, "I am completely overwhelmed") is None
    assert suggest_stance_shift(Stance.STRATEGIST, "Let's plan the quarter") is None
