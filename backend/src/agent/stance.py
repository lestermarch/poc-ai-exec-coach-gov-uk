"""Stance + mood + voice + signal prompt composition (research.md R3).

There is ONE coaching agent. Stance is a *move* expressed through layered system-prompt
composition — never a separate agent (Constitution Principle V).
"""

from __future__ import annotations

from enum import Enum
from pathlib import Path

from signals.provider import WeekProfile

_PROMPTS_DIR = Path(__file__).parent / "prompts"


class Stance(str, Enum):
    STOIC = "stoic"
    LISTENER = "listener"
    STRATEGIST = "strategist"
    MENTOR = "mentor"


class Mood(str, Enum):
    OVERLOADED = "overloaded"
    BALANCED = "balanced"
    ISOLATED = "isolated"


# The frontend reframes stance as "How should I show up today?" (spec FR-007).
AFFORDANCE_TO_STANCE: dict[str, Stance] = {
    "challenge_me": Stance.STRATEGIST,
    "just_listen": Stance.LISTENER,
    "help_me_think": Stance.MENTOR,
    "steady_me": Stance.STOIC,
}

# Words that hint the person is in distress and may need validation first.
_DISTRESS_MARKERS = (
    "overwhelmed", "can't cope", "cannot cope", "exhausted", "burnt out", "burned out",
    "anxious", "panicking", "breaking down", "drowning", "hopeless", "crying",
)


def _read(name: str) -> str:
    return (_PROMPTS_DIR / name).read_text(encoding="utf-8").strip()


def base_instructions() -> str:
    """Base coaching identity + principles, for the deployed (hosted) agent definition.

    The runtime layers stance/mood/signal context per turn on top of this (see
    ``compose_system_prompt``); the hosted agent carries only the stable base + tool guidance.
    """
    return (
        _read("base.md")
        + "\n\nEach turn you may receive a STANCE, a MOOD, and SIGNAL CONTEXT. Adapt your "
        "coaching move accordingly. You may call the get_week_profile tool to ground yourself "
        "in the person's week, but never report bare metrics — always attach a reflective "
        "question."
    )


def _signal_context(profile: WeekProfile | None, opened_hook: str | None) -> str:
    if profile is None:
        return (
            "SIGNAL CONTEXT: No workplace signals are available this week. Coach without "
            "referring to any metrics."
        )
    lines = [
        "SIGNAL CONTEXT (reason from this; never report it back as bare numbers):",
        f"- meetings: {profile.meeting_count} (fragmentation {profile.meeting_fragmentation})",
        f"- focus blocks (60min+): {profile.focus_blocks_60min_plus}",
        f"- time balance: {profile.time_balance}",
        f"- recurring attendees: {', '.join(profile.recurring_attendees) or 'none'}",
        f"- after-hours load: {profile.after_hours_load}",
        f"- accepted/declined ratio: {profile.accepted_vs_declined_ratio}",
    ]
    if opened_hook:
        lines.append(
            f"The person opened the '{opened_hook}' signal. Open with a reflective question "
            f"about it — do not read the number back."
        )
    return "\n".join(lines)


def compose_system_prompt(
    stance: Stance,
    mood: Mood,
    *,
    voice: bool = False,
    week_profile: WeekProfile | None = None,
    opened_hook: str | None = None,
) -> str:
    """Layer the base coaching rules with stance, mood, optional voice, and signal context.

    The base coaching rules are ALWAYS included and identical across stances, so Principles
    I-III hold no matter which stance is active.
    """
    layers = [
        _read("base.md"),
        _read("arc.md"),
        _read(f"stance_{stance.value}.md"),
        _read(f"mood_{mood.value}.md"),
    ]
    if voice:
        layers.append(_read("voice.md"))
    layers.append(_signal_context(week_profile, opened_hook))
    return "\n\n".join(layers)


def suggest_stance_shift(current: Stance, user_message: str) -> Stance | None:
    """Propose (never force) a stance shift to the Listener on detected distress.

    The caller surfaces this as a suggestion; the thread/memory are untouched (FR-010).
    """
    if current is Stance.LISTENER:
        return None
    lowered = user_message.lower()
    if any(marker in lowered for marker in _DISTRESS_MARKERS):
        return Stance.LISTENER
    return None
