"""Mocked Work-IQ provider for the POC.

Reads a local JSON fixture. No real Work-IQ or tenant data is used (Constitution
Principle VII). Swappable for a real connector by implementing ``WorkIQProvider``.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from .provider import WeekProfile, WorkIQProvider

_DEFAULT_FIXTURE = Path(__file__).parent / "fixtures" / "week_profile.json"


class MockWorkIQProvider(WorkIQProvider):
    """Returns the fixture week profile for known users.

    ``none_user_ids`` lets a demo simulate the "no signals available" path so the
    coach's graceful-degradation behaviour (FR-020) can be shown.
    """

    def __init__(
        self,
        fixture_path: Path | str | None = None,
        none_user_ids: Iterable[str] | None = None,
    ) -> None:
        self._fixture_path = Path(fixture_path) if fixture_path else _DEFAULT_FIXTURE
        self._none_user_ids = set(none_user_ids or ())

    def get_week_profile(self, user_id: str) -> WeekProfile | None:
        if user_id in self._none_user_ids:
            return None
        data = json.loads(self._fixture_path.read_text(encoding="utf-8"))
        profile = WeekProfile(**data)
        profile.validate()
        return profile
