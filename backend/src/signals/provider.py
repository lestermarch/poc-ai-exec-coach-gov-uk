"""Work-IQ signal boundary.

This is the single seam through which all workplace signals are read (Constitution
Principle VI). The mock reads a fixture; a real Work-IQ connector is a drop-in replacement
that implements the same ``WorkIQProvider`` protocol — no agent or UI changes required.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

# Field names that count as "metrics" when scanning coach replies (Principle I).
SIGNAL_FIELDS: tuple[str, ...] = (
    "meeting_count",
    "meeting_fragmentation",
    "focus_blocks_60min_plus",
    "time_balance",
    "recurring_attendees",
    "after_hours_load",
    "accepted_vs_declined_ratio",
)


@dataclass
class WeekProfile:
    """A week's worth of workplace signals the coach reasons from."""

    meeting_count: int
    meeting_fragmentation: float
    focus_blocks_60min_plus: int
    time_balance: dict[str, float]
    recurring_attendees: list[str] = field(default_factory=list)
    after_hours_load: float = 0.0
    accepted_vs_declined_ratio: float = 0.0

    def validate(self) -> None:
        """Raise ``ValueError`` if any field is out of its contractual range."""
        if self.meeting_count < 0:
            raise ValueError("meeting_count must be >= 0")
        if self.focus_blocks_60min_plus < 0:
            raise ValueError("focus_blocks_60min_plus must be >= 0")
        for name in ("meeting_fragmentation", "after_hours_load", "accepted_vs_declined_ratio"):
            value = getattr(self, name)
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be within 0.0-1.0, got {value}")
        for key, value in self.time_balance.items():
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"time_balance[{key}] must be within 0.0-1.0, got {value}")
        total = sum(self.time_balance.values())
        if self.time_balance and abs(total - 1.0) > 0.01:
            raise ValueError(f"time_balance values must sum to ~1.0, got {total}")


@runtime_checkable
class WorkIQProvider(Protocol):
    """The swap boundary. Implementations MUST NOT be bypassed by callers."""

    def get_week_profile(self, user_id: str) -> WeekProfile | None:
        """Return the user's week profile, or ``None`` if unavailable.

        Returning ``None`` MUST be valid: the agent degrades gracefully and coaches
        without signal context (FR-020).
        """
        ...
