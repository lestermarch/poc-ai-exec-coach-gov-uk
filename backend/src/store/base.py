"""Durable coaching store — domain models and the ``CoachStore`` protocol.

Cosmos DB is the source of truth for sessions, messages, summaries, and actions (feature 006). The
Foundry conversation is execution state only; its id is owned here on the session record, never in
process memory. Two implementations satisfy this protocol: ``InMemoryCoachStore`` (offline/tests)
and ``CosmosCoachStore`` (live, keyless via managed identity).

All operations are scoped by ``user_id`` (the partition key). ``session_id``/``action_id`` are
opaque handles always looked up under their user — never trusted from a client.
"""

from __future__ import annotations

import itertools
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Protocol, runtime_checkable

# Bounds for the injected memory layer (curated, not a raw dump).
MAX_OPEN_ACTIONS_CONTEXT = 5
MAX_RECENT_SUMMARIES_CONTEXT = 3

# Monotonic sequence for deterministic ordering when timestamps tie (in-memory store).
_seq_counter = itertools.count()


def _next_seq() -> int:
    return next(_seq_counter)


def _now() -> float:
    return time.time()


def _new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


@dataclass
class Session:
    user_id: str
    session_id: str = field(default_factory=lambda: _new_id("sess"))
    foundry_conversation_id: str | None = None
    stance: str = "mentor"
    mood: str = "balanced"
    created_at: float = field(default_factory=_now)
    ended_at: float | None = None
    title: str = "Untitled session"
    summary: str | None = None
    summary_status: str = "pending"  # pending | ok | failed
    close_status: str = "open"  # open | closed
    commitment_action_id: str | None = None
    message_count: int = 0
    seq: int = field(default_factory=_next_seq)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Action:
    user_id: str
    session_id: str
    text: str
    action_id: str = ""
    status: str = "open"  # open | done
    created_at: float = field(default_factory=_now)
    updated_at: float = field(default_factory=_now)
    seq: int = field(default_factory=_next_seq)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Message:
    user_id: str
    session_id: str
    role: str  # user | coach
    text: str
    turn_index: int
    created_at: float = field(default_factory=_now)
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def deterministic_action_id(session_id: str) -> str:
    """One commitment per completed session — a deterministic id makes close idempotent."""
    return f"act-{session_id}"


@runtime_checkable
class CoachStore(Protocol):
    """Durable per-user coaching store. Implementations MUST isolate users by ``user_id``."""

    def create_session(
        self, user_id: str, *, stance: str, mood: str, conversation_id: str | None
    ) -> Session: ...

    def get_session(self, user_id: str, session_id: str) -> Session | None: ...

    def list_sessions(self, user_id: str, *, limit: int = 50) -> list[Session]: ...

    def record_message(
        self, user_id: str, session_id: str, *, role: str, text: str, tags: list[str] | None = None
    ) -> None: ...

    def get_messages(self, user_id: str, session_id: str) -> list[Message]: ...

    def close_session_once(
        self, user_id: str, session_id: str, *, commitment_text: str
    ) -> tuple[Session, Action]:
        """Idempotently close a session: set ``ended_at`` and create exactly one action.

        Closing an already-closed session MUST return the existing session + action (no duplicate).
        """
        ...

    def close_session_no_commitment(self, user_id: str, session_id: str) -> Session:
        """Close a session WITHOUT capturing a commitment (a 'just a chat' close).

        Idempotent. Sets ``ended_at``/``close_status`` but creates no action.
        """
        ...

    def update_summary(
        self, user_id: str, session_id: str, *, summary: str | None, title: str | None, status: str
    ) -> None: ...

    def list_open_actions(self, user_id: str, *, limit: int = MAX_OPEN_ACTIONS_CONTEXT) -> list[Action]: ...

    def list_recent_summaries(
        self, user_id: str, *, limit: int = MAX_RECENT_SUMMARIES_CONTEXT
    ) -> list[str]: ...

    def mark_action_done(self, user_id: str, action_id: str) -> Action | None: ...

    def reset_user(self, user_id: str) -> None: ...
