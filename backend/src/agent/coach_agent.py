"""The single coaching agent (Constitution Principle V).

There is exactly ONE agent identity for the whole product. Stance, mood, modality (text or
voice), and capability are all *inputs* to this one agent — never separate agents or threads.
Text and voice share the same ``AGENT_ID`` and the same per-user thread.
"""

from __future__ import annotations

from signals.provider import WorkIQProvider

from .llm_client import EchoLLMClient, LLMClient
from .memory import MemoryStore
from .stance import Mood, Stance, compose_system_prompt, suggest_stance_shift

# One stable identity for the product's single agent.
AGENT_ID = "exec-coach-agent"


class CoachAgent:
    """One coaching agent over a provider, a memory store, and an LLM client."""

    agent_id = AGENT_ID

    def __init__(
        self,
        provider: WorkIQProvider,
        memory: MemoryStore | None = None,
        llm_client: LLMClient | None = None,
    ) -> None:
        self.provider = provider
        self.memory = memory or MemoryStore()
        self.llm_client = llm_client or EchoLLMClient()

    def turn(
        self,
        *,
        user_id: str,
        session_id: str,
        stance: Stance,
        mood: Mood,
        message: str,
        opened_hook: str | None = None,
        voice: bool = False,
    ) -> dict:
        """Run one coach turn and return the reply plus per-turn quality flags.

        The same ``agent_id`` and per-user ``thread_id`` are used for text and voice.
        """
        from eval.transcript_checks import evaluate_turn  # local import avoids cycles

        thread_id = self.memory.thread_id(user_id)
        self.memory.record_stance(user_id, stance.value)
        profile = self.provider.get_week_profile(user_id)

        system_prompt = compose_system_prompt(
            stance, mood, voice=voice, week_profile=profile, opened_hook=opened_hook
        )
        reply = self.llm_client.complete(
            system_prompt, [{"role": "user", "content": message}], thread_id=thread_id
        )

        return {
            "agent_id": self.agent_id,
            "session_id": session_id,
            "thread_id": thread_id,
            "stance": stance.value,
            "reply": reply,
            "suggested_stance_shift": _shift_value(suggest_stance_shift(stance, message)),
            "quality": evaluate_turn(reply),
        }

    def start_session(self, *, user_id: str) -> dict:
        """Open a session: reuse the user's one thread and surface any follow-up (FR-015)."""
        thread_id = self.memory.thread_id(user_id)
        return {
            "thread_id": thread_id,
            "followup": _commitment_or_none(self.memory.get_commitment(user_id)),
        }

    def wrap_up(self, *, user_id: str, stance: Stance, mood: Mood) -> dict:
        """Close a session with exactly one persisted commitment (FR-014)."""
        thread_id = self.memory.thread_id(user_id)
        profile = self.provider.get_week_profile(user_id)
        system_prompt = (
            compose_system_prompt(stance, mood, week_profile=profile)
            + "\n\nWRAP-UP: Produce ONE small, specific, self-owned COMMITMENT for the person "
            "to act on before the next session. State it as a single sentence."
        )
        text = self.llm_client.complete(
            system_prompt,
            [{"role": "user", "content": "Let's close the session."}],
            thread_id=thread_id,
        )
        commitment = self.memory.set_commitment(user_id, text)
        return {"commitment_id": commitment.commitment_id, "text": commitment.text}

    def reset(self, *, user_id: str) -> None:
        """Wipe the user's coaching memory (FR-016a), incl. any live Foundry conversation."""
        thread_id = self.memory.thread_id(user_id)
        reset_conversation = getattr(self.llm_client, "reset_conversation", None)
        if reset_conversation is not None:
            reset_conversation(thread_id)
        self.memory.reset(user_id)


def _shift_value(shift: Stance | None) -> str | None:
    return shift.value if shift else None


def _commitment_or_none(commitment) -> dict | None:
    if commitment is None:
        return None
    return {"commitment_id": commitment.commitment_id, "text": commitment.text}


# Product-wide singleton accessor. There is one agent; callers MUST go through here rather
# than constructing their own, so the one-agent guarantee holds across the app.
_AGENT: CoachAgent | None = None


def get_coach_agent(
    provider: WorkIQProvider | None = None,
    memory: MemoryStore | None = None,
    llm_client: LLMClient | None = None,
) -> CoachAgent:
    global _AGENT
    if _AGENT is None:
        if provider is None:
            from signals.mock_provider import MockWorkIQProvider

            provider = MockWorkIQProvider()
        _AGENT = CoachAgent(provider, memory=memory, llm_client=llm_client)
    return _AGENT


def reset_coach_agent() -> None:
    """Test hook: drop the singleton so a fresh one can be built."""
    global _AGENT
    _AGENT = None
