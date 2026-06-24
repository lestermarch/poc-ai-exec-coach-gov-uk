"""Persistent per-user coaching memory (research.md R1).

One durable memory/thread per user holds the coaching relationship. For the POC this is an
in-memory store keyed by user id; in deployment the ``thread_id`` maps to a Foundry Agent
Service thread and the standing commitment is cached here for cheap session-open follow-up.

Holds only synthetic/demo content and supports a reset/clear path (Constitution Principle
VII, FR-016a). Memory is strictly isolated per user (FR-016).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field


@dataclass
class Commitment:
    text: str
    commitment_id: str = field(default_factory=lambda: f"cmt-{uuid.uuid4().hex[:8]}")
    status: str = "open"  # open | followed_up


@dataclass
class CoachingMemory:
    user_id: str
    thread_id: str
    standing_commitment: Commitment | None = None
    stance_history: list[str] = field(default_factory=list)


class MemoryStore:
    """In-memory per-user coaching memory. One thread per user."""

    def __init__(self) -> None:
        self._by_user: dict[str, CoachingMemory] = {}

    def get_or_create(self, user_id: str) -> CoachingMemory:
        memory = self._by_user.get(user_id)
        if memory is None:
            memory = CoachingMemory(user_id=user_id, thread_id=f"thr-{uuid.uuid4().hex[:12]}")
            self._by_user[user_id] = memory
        return memory

    def thread_id(self, user_id: str) -> str:
        return self.get_or_create(user_id).thread_id

    def set_commitment(self, user_id: str, text: str) -> Commitment:
        memory = self.get_or_create(user_id)
        memory.standing_commitment = Commitment(text=text)
        return memory.standing_commitment

    def get_commitment(self, user_id: str) -> Commitment | None:
        memory = self._by_user.get(user_id)
        return memory.standing_commitment if memory else None

    def record_stance(self, user_id: str, stance: str) -> None:
        self.get_or_create(user_id).stance_history.append(stance)

    def reset(self, user_id: str) -> None:
        """Wipe a single user's memory only (no cross-user effect)."""
        self._by_user.pop(user_id, None)
