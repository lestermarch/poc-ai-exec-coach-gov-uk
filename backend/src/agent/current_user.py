"""The current-user identity seam (Constitution VII; feature 006 FR-012).

Identity comes from here and nowhere else, so the API never trusts a client-supplied user id.
For the POC this returns a fixed demo user; feature 007 (Entra ID) replaces the body of
``current_user`` to read the authenticated principal — with no change to the memory logic.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class User:
    user_id: str
    display_name: str


def current_user() -> User:
    """Return the current user. POC: a single demo user from the environment."""
    user_id = os.environ.get("DEMO_USER_ID", "demo-user-1")
    return User(user_id=user_id, display_name="Demo user")
