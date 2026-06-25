"""API smoke test for the offline BFF (no Foundry required).

Exercises the session → coach-turn → end → reset surface and the commitment/follow-up loop
(FR-013..FR-016a) end to end against the in-process app.
"""

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from agent.coach_agent import reset_coach_agent  # noqa: E402


@pytest.fixture()
def client():
    reset_coach_agent()
    from api.app import create_app

    app = create_app()
    yield TestClient(app)
    reset_coach_agent()


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_full_loop_commitment_then_followup(client):
    # First session: no prior commitment to follow up.
    start1 = client.post("/api/session/start", json={"stance": "strategist", "mood": "overloaded"}).json()
    assert start1["followup"] is None
    sid1 = start1["session_id"]

    # A coach turn returns the session and quality flags (no internal thread id leaks).
    turn = client.post(
        "/api/coach/turn",
        json={
            "session_id": sid1,
            "stance": "strategist",
            "mood": "overloaded",
            "message": "I'm drowning in meetings.",
        },
    ).json()
    assert turn["session_id"] == sid1
    assert "thread_id" not in turn
    assert turn["quality"]["has_question"] is True

    # End session -> exactly one commitment, persisted as an action.
    end = client.post(
        "/api/session/end",
        json={"session_id": sid1, "stance": "strategist", "mood": "overloaded"},
    ).json()
    assert end["state"] == "closed"
    assert end["commitment"]["text"]

    # The action appears in the actions list and the session has a summary.
    actions = client.get("/api/actions").json()["actions"]
    assert any(a["text"] == end["commitment"]["text"] for a in actions)
    sessions = client.get("/api/sessions").json()["sessions"]
    assert any(s["session_id"] == sid1 and s["summary"] for s in sessions)

    # Second session: the prior open commitment is surfaced for follow-up.
    start2 = client.post("/api/session/start", json={"stance": "mentor", "mood": "balanced"}).json()
    assert start2["followup"]["text"] == end["commitment"]["text"]

    # Reset wipes the user's memory.
    client.post("/api/session/reset", json={})
    start3 = client.post("/api/session/start", json={"stance": "mentor", "mood": "balanced"}).json()
    assert start3["followup"] is None


def test_unknown_session_is_404(client):
    r = client.post(
        "/api/coach/turn",
        json={"session_id": "nope", "stance": "mentor", "mood": "balanced", "message": "hi"},
    )
    assert r.status_code == 404


def test_session_detail_and_action_done(client):
    sid = client.post("/api/session/start", json={"stance": "mentor", "mood": "balanced"}).json()["session_id"]
    client.post("/api/coach/turn", json={"session_id": sid, "stance": "mentor", "mood": "balanced", "message": "hello"})
    detail = client.get(f"/api/sessions/{sid}").json()
    assert [m["role"] for m in detail["messages"]] == ["user", "coach"]

    end = client.post("/api/session/end", json={"session_id": sid, "stance": "mentor", "mood": "balanced"}).json()
    action_id = end["commitment"]["commitment_id"]
    done = client.post(f"/api/actions/{action_id}/done").json()
    assert done["status"] == "done"
    # No longer surfaced as an open follow-up.
    start = client.post("/api/session/start", json={"stance": "mentor", "mood": "balanced"}).json()
    assert start["followup"] is None


def test_end_session_without_commitment(client):
    sid = client.post("/api/session/start", json={"stance": "listener", "mood": "isolated"}).json()["session_id"]
    client.post("/api/coach/turn", json={"session_id": sid, "stance": "listener", "mood": "isolated", "message": "just venting"})
    end = client.post(
        "/api/session/end",
        json={"session_id": sid, "stance": "listener", "mood": "isolated", "capture_commitment": False},
    ).json()
    assert end["state"] == "closed"
    assert end["captured_commitment"] is False
    assert end["commitment"] is None
    # No commitment captured -> nothing to follow up next session.
    start = client.post("/api/session/start", json={"stance": "mentor", "mood": "balanced"}).json()
    assert start["followup"] is None
    # ...but the session is still summarised and listed.
    sessions = client.get("/api/sessions").json()["sessions"]
    assert any(s["session_id"] == sid for s in sessions)


def test_session_themes(client):
    sid = client.post("/api/session/start", json={"stance": "mentor", "mood": "balanced"}).json()["session_id"]
    client.post("/api/coach/turn", json={"session_id": sid, "stance": "mentor", "mood": "balanced", "message": "too much on"})
    body = client.get(f"/api/sessions/{sid}/themes").json()
    themes = body["themes"]
    assert isinstance(themes, list) and len(themes) >= 1
    assert all(isinstance(t, str) and t for t in themes)
    # Coaching-arc phase for the UI (best-effort) is one of the three phases.
    assert body["phase"] in ("explore", "focus", "act")


def test_voice_roleplay_plan(client):
    r = client.post(
        "/api/voice/roleplay/plan",
        json={
            "user_id": "demo-user-1",
            "stance": "strategist",
            "mood": "overloaded",
            "counterpart": "a sceptical senior stakeholder",
        },
    )
    assert r.status_code == 200
    plan = r.json()
    assert plan["phase"] == "counterpart"
    assert plan["config"]["turn_detection"]["type"] == "server_vad"
    # Coaching policy + role-play framing + signal grounding present in the instructions.
    instr = plan["config"]["instructions"]
    assert "VOICE MODE" in instr and "ROLE-PLAY" in instr and "sceptical senior stakeholder" in instr

