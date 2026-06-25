"""Unit tests for the CoachStore (in-memory impl) — durability shape, isolation, idempotent close."""

from store.memory_store import InMemoryCoachStore
from store.base import deterministic_action_id


def _store():
    return InMemoryCoachStore()


def test_create_get_list_sessions():
    s = _store()
    sess = s.create_session("u1", stance="mentor", mood="balanced", conversation_id="conv-1")
    assert s.get_session("u1", sess.session_id) is sess
    assert s.get_session("u1", "nope") is None
    listed = s.list_sessions("u1")
    assert len(listed) == 1 and listed[0].session_id == sess.session_id


def test_record_and_get_messages():
    s = _store()
    sess = s.create_session("u1", stance="mentor", mood="balanced", conversation_id="c")
    s.record_message("u1", sess.session_id, role="user", text="hi")
    s.record_message("u1", sess.session_id, role="coach", text="what's on your mind?")
    msgs = s.get_messages("u1", sess.session_id)
    assert [m.role for m in msgs] == ["user", "coach"]
    assert s.get_session("u1", sess.session_id).message_count == 2


def test_close_is_idempotent_one_action_per_session():
    s = _store()
    sess = s.create_session("u1", stance="mentor", mood="balanced", conversation_id="c")
    _, a1 = s.close_session_once("u1", sess.session_id, commitment_text="decline a meeting")
    _, a2 = s.close_session_once("u1", sess.session_id, commitment_text="something else")
    assert a1.action_id == a2.action_id == deterministic_action_id(sess.session_id)
    assert a1.text == "decline a meeting"  # not overwritten on the second close
    assert s.get_session("u1", sess.session_id).close_status == "closed"


def test_open_actions_accumulate_and_bound():
    s = _store()
    for i in range(7):
        sess = s.create_session("u1", stance="mentor", mood="balanced", conversation_id=f"c{i}")
        s.close_session_once("u1", sess.session_id, commitment_text=f"commitment {i}")
    open_actions = s.list_open_actions("u1", limit=5)
    assert len(open_actions) == 5  # bounded
    # Most recent first.
    assert open_actions[0].text == "commitment 6"


def test_mark_action_done_removes_from_open():
    s = _store()
    sess = s.create_session("u1", stance="mentor", mood="balanced", conversation_id="c")
    _, action = s.close_session_once("u1", sess.session_id, commitment_text="do the thing")
    assert any(a.action_id == action.action_id for a in s.list_open_actions("u1"))
    s.mark_action_done("u1", action.action_id)
    assert not any(a.action_id == action.action_id for a in s.list_open_actions("u1"))


def test_recent_summaries():
    s = _store()
    sess = s.create_session("u1", stance="mentor", mood="balanced", conversation_id="c")
    s.close_session_once("u1", sess.session_id, commitment_text="x")
    s.update_summary("u1", sess.session_id, summary="A productive reflection.", title="Reflect", status="ok")
    assert s.list_recent_summaries("u1") == ["A productive reflection."]


def test_users_are_isolated():
    s = _store()
    s1 = s.create_session("u1", stance="mentor", mood="balanced", conversation_id="c1")
    s.close_session_once("u1", s1.session_id, commitment_text="u1 commitment")
    s2 = s.create_session("u2", stance="mentor", mood="balanced", conversation_id="c2")
    assert s.get_session("u2", s1.session_id) is None  # cannot see another user's session
    assert s.list_open_actions("u2") == []
    assert len(s.list_open_actions("u1")) == 1
    assert s.list_sessions("u1")[0].session_id == s1.session_id
    assert s.list_sessions("u2")[0].session_id == s2.session_id


def test_close_without_commitment_creates_no_action():
    s = _store()
    sess = s.create_session("u1", stance="listener", mood="isolated", conversation_id="c")
    closed = s.close_session_no_commitment("u1", sess.session_id)
    assert closed.close_status == "closed"
    assert closed.commitment_action_id is None
    assert s.list_open_actions("u1") == []  # no action captured
    # Idempotent.
    s.close_session_no_commitment("u1", sess.session_id)
    assert s.list_open_actions("u1") == []


def test_reset_is_per_user_only():
    s = _store()
    a = s.create_session("u1", stance="mentor", mood="balanced", conversation_id="c1")
    s.close_session_once("u1", a.session_id, commitment_text="u1")
    b = s.create_session("u2", stance="mentor", mood="balanced", conversation_id="c2")
    s.close_session_once("u2", b.session_id, commitment_text="u2")
    s.reset_user("u1")
    assert s.list_sessions("u1") == []
    assert s.list_open_actions("u1") == []
    assert len(s.list_sessions("u2")) == 1
    assert len(s.list_open_actions("u2")) == 1
