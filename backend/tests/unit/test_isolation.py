"""Per-user isolation at the agent level (US2, FR-009).

Two users must never share a thread/conversation handle or each other's commitments, and reset
must affect only the named user.
"""

from agent.coach_agent import CoachAgent
from agent.llm_client import EchoLLMClient
from agent.stance import Mood, Stance
from signals.mock_provider import MockWorkIQProvider


def _agent():
    return CoachAgent(MockWorkIQProvider(), llm_client=EchoLLMClient())


def test_two_users_get_distinct_threads():
    agent = _agent()
    a = agent.turn(user_id="u1", session_id="s", stance=Stance.MENTOR, mood=Mood.BALANCED, message="hi")
    b = agent.turn(user_id="u2", session_id="s", stance=Stance.MENTOR, mood=Mood.BALANCED, message="hi")
    assert a["thread_id"] != b["thread_id"]


def test_commitments_do_not_leak():
    agent = _agent()
    agent.wrap_up(user_id="u1", stance=Stance.MENTOR, mood=Mood.BALANCED)
    assert agent.memory.get_commitment("u1") is not None
    assert agent.memory.get_commitment("u2") is None


def test_reset_affects_one_user_only():
    agent = _agent()
    agent.wrap_up(user_id="u1", stance=Stance.MENTOR, mood=Mood.BALANCED)
    agent.wrap_up(user_id="u2", stance=Stance.MENTOR, mood=Mood.BALANCED)
    agent.reset(user_id="u1")
    assert agent.memory.get_commitment("u1") is None
    assert agent.memory.get_commitment("u2") is not None


def test_reset_clears_live_conversation_hook():
    """reset() must call the client's reset_conversation when present (live path)."""
    calls = []

    class SpyClient(EchoLLMClient):
        def reset_conversation(self, thread_id):
            calls.append(thread_id)

    agent = CoachAgent(MockWorkIQProvider(), llm_client=SpyClient())
    tid = agent.memory.thread_id("u1")
    agent.reset(user_id="u1")
    assert calls == [tid]
