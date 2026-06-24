"""Architecture test: there is exactly ONE coaching agent (Principle V)."""

from agent.coach_agent import AGENT_ID, CoachAgent, get_coach_agent, reset_coach_agent
from agent.llm_client import EchoLLMClient
from agent.stance import Mood, Stance
from signals.mock_provider import MockWorkIQProvider


def setup_function():
    reset_coach_agent()


def teardown_function():
    reset_coach_agent()


def test_singleton_accessor_returns_same_instance():
    a = get_coach_agent(MockWorkIQProvider(), llm_client=EchoLLMClient())
    b = get_coach_agent()
    assert a is b
    assert a.agent_id == AGENT_ID


def test_text_and_voice_share_one_agent_and_thread():
    agent = CoachAgent(MockWorkIQProvider(), llm_client=EchoLLMClient())
    text = agent.turn(
        user_id="u1", session_id="s1", stance=Stance.MENTOR, mood=Mood.BALANCED,
        message="hi", voice=False,
    )
    voice = agent.turn(
        user_id="u1", session_id="s2", stance=Stance.MENTOR, mood=Mood.BALANCED,
        message="hi again", voice=True,
    )
    assert text["agent_id"] == voice["agent_id"] == AGENT_ID
    assert text["thread_id"] == voice["thread_id"]  # one thread per user across modalities


def test_stance_change_keeps_same_thread():
    agent = CoachAgent(MockWorkIQProvider(), llm_client=EchoLLMClient())
    first = agent.turn(
        user_id="u2", session_id="s1", stance=Stance.STRATEGIST, mood=Mood.BALANCED, message="a"
    )
    second = agent.turn(
        user_id="u2", session_id="s1", stance=Stance.LISTENER, mood=Mood.BALANCED, message="b"
    )
    assert first["thread_id"] == second["thread_id"]
