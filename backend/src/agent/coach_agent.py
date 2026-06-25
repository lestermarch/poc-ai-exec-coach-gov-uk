"""The single coaching agent (Constitution Principle V).

There is exactly ONE agent identity. Stance, mood, modality, and capability are inputs to this one
agent. Durable state lives in a ``CoachStore`` (feature 006): each session is its own record + its
own Foundry conversation; a curated memory layer (open actions + recent summaries) is injected each
turn so the coach follows up commitments. Identity comes from the ``current_user`` seam — the agent
never trusts a client-supplied user id.
"""

from __future__ import annotations

from signals.provider import WorkIQProvider

from store.base import CoachStore
from store.factory import get_store

from .current_user import current_user
from .llm_client import EchoLLMClient, LLMClient
from .stance import Mood, Stance, compose_system_prompt, suggest_stance_shift

AGENT_ID = "exec-coach-agent"


class SessionNotFound(Exception):
    """Raised when a session id is not found for the current user."""


class CoachAgent:
    """One coaching agent over a provider, a durable store, and an LLM client."""

    agent_id = AGENT_ID

    def __init__(
        self,
        provider: WorkIQProvider,
        store: CoachStore | None = None,
        llm_client: LLMClient | None = None,
    ) -> None:
        self.provider = provider
        self.store = store or get_store()
        self.llm_client = llm_client or EchoLLMClient()

    # --- memory layer -------------------------------------------------------------------

    def _memory_context(self, user_id: str) -> str:
        """Curated, bounded memory: open commitments (latest first) + recent summaries."""
        open_actions = self.store.list_open_actions(user_id)
        summaries = self.store.list_recent_summaries(user_id)
        if not open_actions and not summaries:
            return ""
        lines = [
            "MEMORY FROM PREVIOUS SESSIONS — use this to follow up and track progress. Open the "
            "session by following up the most relevant open commitment first; do not enumerate "
            "everything."
        ]
        if open_actions:
            lines.append("Open commitments (most recent first):")
            lines += [f"- {a.text}" for a in open_actions]
        if summaries:
            lines.append("Recent session summaries:")
            lines += [f"- {s}" for s in summaries]
        return "\n".join(lines)

    # --- session lifecycle --------------------------------------------------------------

    def start_session(self, *, stance: Stance, mood: Mood) -> dict:
        """Open a new session (its own conversation) and surface the latest open commitment."""
        user = current_user()
        conversation_id = self.llm_client.create_conversation()
        session = self.store.create_session(
            user.user_id, stance=stance.value, mood=mood.value, conversation_id=conversation_id
        )
        open_actions = self.store.list_open_actions(user.user_id, limit=1)
        followup = (
            {"commitment_id": open_actions[0].action_id, "text": open_actions[0].text}
            if open_actions
            else None
        )
        return {"session_id": session.session_id, "followup": followup}

    def turn(
        self,
        *,
        session_id: str,
        stance: Stance,
        mood: Mood,
        message: str,
        opened_hook: str | None = None,
        voice: bool = False,
    ) -> dict:
        """Run one coach turn, grounded in Work-IQ + the memory layer, and persist both messages."""
        from eval.transcript_checks import evaluate_turn

        user = current_user()
        session = self.store.get_session(user.user_id, session_id)
        if session is None:
            raise SessionNotFound(session_id)

        self.store.record_message(user.user_id, session_id, role="user", text=message)
        profile = self.provider.get_week_profile(user.user_id)

        system_prompt = compose_system_prompt(
            stance, mood, voice=voice, week_profile=profile, opened_hook=opened_hook
        )
        memory = self._memory_context(user.user_id)
        if memory:
            system_prompt = f"{system_prompt}\n\n{memory}"

        reply = self.llm_client.complete(
            system_prompt,
            [{"role": "user", "content": message}],
            conversation_id=session.foundry_conversation_id,
        )
        self.store.record_message(user.user_id, session_id, role="coach", text=reply)

        return {
            "session_id": session_id,
            "stance": stance.value,
            "reply": reply,
            "suggested_stance_shift": _shift_value(suggest_stance_shift(stance, message)),
            "quality": evaluate_turn(reply),
        }

    def end_session(
        self, *, session_id: str, stance: Stance, mood: Mood, capture_commitment: bool = True
    ) -> dict:
        """Close a session. Optionally capture exactly one commitment.

        ``capture_commitment=True`` keeps the behaviour-change loop (Principle IV) — one action
        plus a summary. ``capture_commitment=False`` is a 'just a chat' close: the session is
        summarised but no commitment is captured (the user is not obliged to commit).
        """
        user = current_user()
        session = self.store.get_session(user.user_id, session_id)
        if session is None:
            raise SessionNotFound(session_id)
        profile = self.provider.get_week_profile(user.user_id)

        commitment = None
        if capture_commitment:
            commitment_prompt = (
                compose_system_prompt(stance, mood, week_profile=profile)
                + "\n\nWRAP-UP: Produce ONE small, specific, self-owned COMMITMENT for the person "
                "to act on before the next session. State it as a single sentence."
            )
            commitment_text = self.llm_client.complete(
                commitment_prompt,
                [{"role": "user", "content": "Let's close the session."}],
                conversation_id=session.foundry_conversation_id,
            )
            _, action = self.store.close_session_once(
                user.user_id, session_id, commitment_text=commitment_text
            )
            commitment = {"commitment_id": action.action_id, "text": action.text}
        else:
            self.store.close_session_no_commitment(user.user_id, session_id)

        # Best-effort: summary + title (never blocks the close).
        self._summarise_best_effort(user.user_id, session_id, stance, mood, profile)

        return {"captured_commitment": capture_commitment, "commitment": commitment}

    def wrap_up(self, *, session_id: str, stance: Stance, mood: Mood) -> dict:
        """Backward-compatible alias: close with a captured commitment."""
        result = self.end_session(
            session_id=session_id, stance=stance, mood=mood, capture_commitment=True
        )
        return result["commitment"]

    def extract_themes(self, *, session_id: str) -> list[str]:
        """Pull a short, evolving set of key themes from the session so far (best-effort).

        Returns up to ~4 short theme phrases the UI surfaces in the side panel. Reflective, not a
        metrics readout. Returns [] on any failure or for an empty/unknown session.
        """
        user = current_user()
        session = self.store.get_session(user.user_id, session_id)
        if session is None:
            return []
        messages = self.store.get_messages(user.user_id, session_id)
        if not messages:
            return []
        transcript = "\n".join(f"{m.role}: {m.text}" for m in messages)
        prompt = (
            "THEMES: From the coaching conversation below, name 2-4 short themes (1-3 words each, "
            "e.g. 'Workload', 'Delegation', 'Boundaries') that are emerging. One per line, no "
            "numbering, no metrics.\n\nCONVERSATION:\n" + transcript
        )
        try:
            raw = self.llm_client.complete(
                prompt, [{"role": "user", "content": "List the themes."}], conversation_id=None
            )
        except Exception:
            return []
        themes = []
        for line in raw.splitlines():
            t = line.strip().lstrip("-*0123456789. ").strip()
            if t and len(t) <= 40:
                themes.append(t)
        return themes[:4]

    def infer_phase(self, *, session_id: str) -> str:
        """Best-effort read of the coaching-arc phase for the UI (constitution Principle II).

        Returns one of ``explore`` | ``focus`` | ``act``. The *coaching* itself adapts from the arc
        prompt layer; this is only a cosmetic signal for the side panel, so it falls back to
        ``explore`` on any failure or for an empty/unknown session and never affects a turn.
        """
        user = current_user()
        session = self.store.get_session(user.user_id, session_id)
        if session is None:
            return "explore"
        messages = self.store.get_messages(user.user_id, session_id)
        if not messages:
            return "explore"
        transcript = "\n".join(f"{m.role}: {m.text}" for m in messages)
        prompt = (
            "PHASE: Classify the coaching conversation below into exactly one phase and reply with "
            "ONLY that single lowercase word.\n"
            "- explore: still ambiguous; the person is unpacking it; new facts keep surfacing.\n"
            "- focus: the problem is becoming clearer; themes recur; they ask 'what should I do?'.\n"
            "- act: they want options; it has settled on one challenge; they are ready to move.\n\n"
            "CONVERSATION:\n" + transcript
        )
        try:
            raw = self.llm_client.complete(
                prompt,
                [{"role": "user", "content": "Reply with one word: explore, focus, or act."}],
                conversation_id=None,
            )
        except Exception:
            return "explore"
        word = raw.strip().lower().split()[0].strip(".,:;!\"'") if raw.strip() else ""
        return word if word in ("explore", "focus", "act") else "explore"

    def _summarise_best_effort(self, user_id, session_id, stance, mood, profile) -> None:
        try:
            prompt = (
                compose_system_prompt(stance, mood, week_profile=profile)
                + "\n\nSUMMARISE: In 2-3 sentences, summarise this coaching session and what the "
                "person is focusing on. Reflect themes; do NOT restate raw metrics."
            )
            summary = self.llm_client.complete(
                prompt,
                [{"role": "user", "content": "Summarise the session."}],
                conversation_id=None,
            )
            title = _title_from(summary)
            self.store.update_summary(
                user_id, session_id, summary=summary, title=title, status="ok"
            )
        except Exception:
            self.store.update_summary(
                user_id, session_id, summary=None, title=None, status="failed"
            )

    def reset(self) -> None:
        """Wipe the current user's durable memory (per-user only)."""
        user = current_user()
        self.store.reset_user(user.user_id)

    # --- read models for the API --------------------------------------------------------

    def list_sessions(self) -> list[dict]:
        user = current_user()
        return [
            {
                "session_id": s.session_id,
                "title": s.title,
                "summary": s.summary,
                "created_at": s.created_at,
                "ended_at": s.ended_at,
                "stance": s.stance,
                "mood": s.mood,
                "message_count": s.message_count,
            }
            for s in self.store.list_sessions(user.user_id)
        ]

    def get_session_detail(self, session_id: str) -> dict | None:
        user = current_user()
        session = self.store.get_session(user.user_id, session_id)
        if session is None:
            return None
        messages = self.store.get_messages(user.user_id, session_id)
        return {
            "session_id": session.session_id,
            "title": session.title,
            "summary": session.summary,
            "created_at": session.created_at,
            "ended_at": session.ended_at,
            "messages": [{"role": m.role, "text": m.text} for m in messages],
        }

    def list_actions(self) -> list[dict]:
        user = current_user()
        return [
            {"action_id": a.action_id, "text": a.text, "status": a.status, "created_at": a.created_at}
            for a in self.store.list_open_actions(user.user_id, limit=50)
        ]

    def mark_action_done(self, action_id: str) -> dict | None:
        user = current_user()
        action = self.store.mark_action_done(user.user_id, action_id)
        if action is None:
            return None
        return {"action_id": action.action_id, "text": action.text, "status": action.status}


def _shift_value(shift: Stance | None) -> str | None:
    return shift.value if shift else None


def _title_from(summary: str) -> str:
    words = (summary or "").strip().split()
    if not words:
        return "Coaching session"
    return " ".join(words[:6]).rstrip(".,:;") or "Coaching session"


# Product-wide singleton accessor.
_AGENT: CoachAgent | None = None


def get_coach_agent(
    provider: WorkIQProvider | None = None,
    store: CoachStore | None = None,
    llm_client: LLMClient | None = None,
) -> CoachAgent:
    global _AGENT
    if _AGENT is None:
        if provider is None:
            from signals.mock_provider import MockWorkIQProvider

            provider = MockWorkIQProvider()
        _AGENT = CoachAgent(provider, store=store, llm_client=llm_client)
    return _AGENT


def reset_coach_agent() -> None:
    """Test hook: drop the singleton so a fresh one can be built."""
    global _AGENT
    _AGENT = None
