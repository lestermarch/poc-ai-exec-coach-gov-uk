"""Architecture test: there is exactly ONE coaching agent; sessions persist via the store."""

from agent.coach_agent import AGENT_ID, CoachAgent, SessionNotFound, get_coach_agent, reset_coach_agent
from agent.current_user import current_user
from agent.llm_client import EchoLLMClient
from agent.stance import Mood, Stance
from signals.mock_provider import MockWorkIQProvider
from store.memory_store import InMemoryCoachStore


def setup_function():
    reset_coach_agent()


def teardown_function():
    reset_coach_agent()


def _agent():
    return CoachAgent(MockWorkIQProvider(), store=InMemoryCoachStore(), llm_client=EchoLLMClient())


def test_singleton_accessor_returns_same_instance():
    a = get_coach_agent(MockWorkIQProvider(), store=InMemoryCoachStore(), llm_client=EchoLLMClient())
    b = get_coach_agent()
    assert a is b
    assert a.agent_id == AGENT_ID


def test_one_agent_id_across_turns():
    agent = _agent()
    sid = agent.start_session(stance=Stance.MENTOR, mood=Mood.BALANCED)["session_id"]
    t1 = agent.turn(session_id=sid, stance=Stance.MENTOR, mood=Mood.BALANCED, message="hi")
    t2 = agent.turn(session_id=sid, stance=Stance.MENTOR, mood=Mood.BALANCED, message="more", voice=True)
    assert agent.agent_id == AGENT_ID
    assert t1["session_id"] == t2["session_id"] == sid  # one session across text + voice


def test_stance_change_keeps_same_session():
    agent = _agent()
    sid = agent.start_session(stance=Stance.STRATEGIST, mood=Mood.BALANCED)["session_id"]
    a = agent.turn(session_id=sid, stance=Stance.STRATEGIST, mood=Mood.BALANCED, message="a")
    b = agent.turn(session_id=sid, stance=Stance.LISTENER, mood=Mood.BALANCED, message="b")
    assert a["session_id"] == b["session_id"]
    uid = current_user().user_id
    assert agent.store.get_session(uid, sid).message_count == 4  # 2 user + 2 coach


def test_unknown_session_raises():
    agent = _agent()
    try:
        agent.turn(session_id="nope", stance=Stance.MENTOR, mood=Mood.BALANCED, message="x")
    except SessionNotFound:
        return
    raise AssertionError("expected SessionNotFound")
