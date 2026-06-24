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
    user = "demo-user-1"

    # First session: no prior commitment to follow up.
    start1 = client.post("/api/session/start", json={"user_id": user}).json()
    assert start1["followup"] is None
    thread1 = start1["thread_id"]

    # A coach turn returns the one agent, the thread, and quality flags.
    turn = client.post(
        "/api/coach/turn",
        json={
            "user_id": user,
            "session_id": start1["session_id"],
            "stance": "strategist",
            "mood": "overloaded",
            "message": "I'm drowning in meetings.",
        },
    ).json()
    assert turn["thread_id"] == thread1
    assert turn["quality"]["has_question"] is True

    # End session -> exactly one commitment, persisted.
    end = client.post(
        "/api/session/end", json={"user_id": user, "session_id": start1["session_id"]}
    ).json()
    assert end["state"] == "closed"
    assert end["commitment"]["text"]

    # Second session: same thread, and the prior commitment is surfaced for follow-up.
    start2 = client.post("/api/session/start", json={"user_id": user}).json()
    assert start2["thread_id"] == thread1
    assert start2["followup"]["text"] == end["commitment"]["text"]

    # Reset wipes the user's memory.
    client.post("/api/session/reset", json={"user_id": user})
    start3 = client.post("/api/session/start", json={"user_id": user}).json()
    assert start3["followup"] is None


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

