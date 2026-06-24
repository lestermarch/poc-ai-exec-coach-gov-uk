"""Live Cosmos store smoke test (US1 durability) — skipped without COSMOS_ENDPOINT.

Requires the Cosmos account + the running identity holding the Cosmos SQL data role. Verifies the
full round-trip and per-user isolation against real Cosmos.
"""

import os
import uuid

import pytest

pytestmark = pytest.mark.skipif(
    not os.environ.get("COSMOS_ENDPOINT"),
    reason="requires a live Cosmos endpoint + data-plane role",
)


def _store():
    from store.cosmos_store import CosmosCoachStore

    return CosmosCoachStore()


def test_cosmos_round_trip_and_isolation():
    s = _store()
    u1 = f"itest-{uuid.uuid4().hex[:8]}"
    u2 = f"itest-{uuid.uuid4().hex[:8]}"
    try:
        sess = s.create_session(u1, stance="strategist", mood="overloaded", conversation_id="conv-x")
        assert s.get_session(u1, sess.session_id).session_id == sess.session_id

        s.record_message(u1, sess.session_id, role="user", text="I'm overloaded")
        s.record_message(u1, sess.session_id, role="coach", text="What matters most?")
        msgs = s.get_messages(u1, sess.session_id)
        assert [m.role for m in msgs] == ["user", "coach"]

        _, action = s.close_session_once(u1, sess.session_id, commitment_text="decline a meeting")
        # Idempotent: second close returns the same action.
        _, action2 = s.close_session_once(u1, sess.session_id, commitment_text="other")
        assert action.action_id == action2.action_id
        assert action.text == "decline a meeting"

        s.update_summary(u1, sess.session_id, summary="A heavy week reflected on.", title="Heavy week", status="ok")
        assert s.list_recent_summaries(u1) == ["A heavy week reflected on."]
        assert len(s.list_open_actions(u1)) == 1

        # Isolation: u2 sees nothing of u1.
        assert s.get_session(u2, sess.session_id) is None
        assert s.list_open_actions(u2) == []

        s.mark_action_done(u1, action.action_id)
        assert s.list_open_actions(u1) == []
    finally:
        s.reset_user(u1)
        s.reset_user(u2)
        assert s.list_sessions(u1) == []
