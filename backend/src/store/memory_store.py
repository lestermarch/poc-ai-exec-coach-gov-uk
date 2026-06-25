"""In-memory CoachStore — offline dev and tests (no durability).

Implements the same protocol and semantics as the Cosmos store (idempotent close, bounded queries,
per-user isolation) so ``coach_agent`` is agnostic to which store backs it.
"""

from __future__ import annotations

from .base import (
    Action,
    CoachStore,
    Message,
    Session,
    deterministic_action_id,
    _now,
)


class InMemoryCoachStore(CoachStore):
    def __init__(self) -> None:
        self._sessions: dict[str, dict[str, Session]] = {}  # user_id -> session_id -> Session
        self._actions: dict[str, dict[str, Action]] = {}  # user_id -> action_id -> Action
        self._messages: dict[str, list[Message]] = {}  # session_id -> [Message]

    def create_session(self, user_id, *, stance, mood, conversation_id) -> Session:
        session = Session(
            user_id=user_id, stance=stance, mood=mood, foundry_conversation_id=conversation_id
        )
        self._sessions.setdefault(user_id, {})[session.session_id] = session
        return session

    def get_session(self, user_id, session_id) -> Session | None:
        return self._sessions.get(user_id, {}).get(session_id)

    def list_sessions(self, user_id, *, limit=50) -> list[Session]:
        sessions = list(self._sessions.get(user_id, {}).values())
        sessions.sort(key=lambda s: s.seq, reverse=True)
        return sessions[:limit]

    def record_message(self, user_id, session_id, *, role, text, tags=None) -> None:
        session = self.get_session(user_id, session_id)
        if session is None:
            raise KeyError("session not found")
        msgs = self._messages.setdefault(session_id, [])
        msgs.append(
            Message(
                user_id=user_id,
                session_id=session_id,
                role=role,
                text=text,
                turn_index=len(msgs),
                tags=tags or [],
            )
        )
        session.message_count = len(msgs)

    def get_messages(self, user_id, session_id) -> list[Message]:
        if self.get_session(user_id, session_id) is None:
            return []
        return list(self._messages.get(session_id, []))

    def close_session_once(self, user_id, session_id, *, commitment_text):
        session = self.get_session(user_id, session_id)
        if session is None:
            raise KeyError("session not found")
        action_id = deterministic_action_id(session_id)
        if session.close_status == "closed" and session.commitment_action_id:
            return session, self._actions.get(user_id, {})[session.commitment_action_id]
        action = Action(
            user_id=user_id, session_id=session_id, text=commitment_text, action_id=action_id
        )
        self._actions.setdefault(user_id, {})[action_id] = action
        session.ended_at = _now()
        session.close_status = "closed"
        session.commitment_action_id = action_id
        return session, action

    def close_session_no_commitment(self, user_id, session_id) -> Session:
        session = self.get_session(user_id, session_id)
        if session is None:
            raise KeyError("session not found")
        if session.close_status != "closed":
            session.ended_at = _now()
            session.close_status = "closed"
        return session

    def update_summary(self, user_id, session_id, *, summary, title, status) -> None:
        session = self.get_session(user_id, session_id)
        if session is None:
            return
        session.summary = summary
        if title:
            session.title = title
        session.summary_status = status

    def list_open_actions(self, user_id, *, limit=5) -> list[Action]:
        actions = [a for a in self._actions.get(user_id, {}).values() if a.status == "open"]
        actions.sort(key=lambda a: a.seq, reverse=True)
        return actions[:limit]

    def list_recent_summaries(self, user_id, *, limit=3) -> list[str]:
        ended = [
            s
            for s in self._sessions.get(user_id, {}).values()
            if s.ended_at and s.summary
        ]
        ended.sort(key=lambda s: s.seq, reverse=True)
        return [s.summary for s in ended[:limit] if s.summary]

    def mark_action_done(self, user_id, action_id) -> Action | None:
        action = self._actions.get(user_id, {}).get(action_id)
        if action is None:
            return None
        action.status = "done"
        action.updated_at = _now()
        return action

    def reset_user(self, user_id) -> None:
        sessions = self._sessions.pop(user_id, {})
        for sid in sessions:
            self._messages.pop(sid, None)
        self._actions.pop(user_id, None)
