"""Thin backend-for-frontend (BFF) for the Executive Coaching Agent POC.

The BFF is the only component that talks to Foundry and holds credentials. It exposes the
session / coach-turn / reset surface from `contracts/`. It runs fully offline using the
deterministic ``EchoLLMClient`` (no Foundry needed) so the text + commitment loop can be
demonstrated and tested; set Foundry env vars to switch to the live client.

There is ONE coaching agent behind all endpoints (Constitution Principle V).
"""

from __future__ import annotations

import os
import uuid

from fastapi import FastAPI
from pydantic import BaseModel

from agent.coach_agent import get_coach_agent
from agent.llm_client import EchoLLMClient
from agent.stance import Mood, Stance
from signals.mock_provider import MockWorkIQProvider


# Request models are module-level so FastAPI can resolve them under
# `from __future__ import annotations` (stringified hints resolve via module globals).
class StartReq(BaseModel):
    user_id: str
    stance: Stance = Stance.MENTOR
    mood: Mood = Mood.BALANCED
    modality: str = "text"


class TurnReq(BaseModel):
    user_id: str
    session_id: str
    stance: Stance
    mood: Mood
    message: str
    opened_hook: str | None = None
    voice: bool = False


class EndReq(BaseModel):
    user_id: str
    session_id: str
    stance: Stance = Stance.MENTOR
    mood: Mood = Mood.BALANCED


class ResetReq(BaseModel):
    user_id: str


class VoicePlanReq(BaseModel):
    user_id: str
    stance: Stance = Stance.MENTOR
    mood: Mood = Mood.BALANCED
    counterpart: str
    objective: str = "Practise opening the conversation and handling pushback."


def _build_llm_client():
    """Use Foundry when configured, otherwise the offline echo client."""
    if os.environ.get("FOUNDRY_PROJECT_ENDPOINT"):
        from agent.foundry_client import FoundryLLMClient

        return FoundryLLMClient()
    return EchoLLMClient()


def create_app() -> FastAPI:
    app = FastAPI(title="Executive Coaching Agent (POC)")
    agent = get_coach_agent(MockWorkIQProvider(), llm_client=_build_llm_client())

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok", "agent_id": agent.agent_id}

    @app.post("/api/session/start")
    def start_session(req: StartReq) -> dict:
        info = agent.start_session(user_id=req.user_id)
        return {"session_id": f"sess-{uuid.uuid4().hex[:8]}", **info}

    @app.post("/api/coach/turn")
    def coach_turn(req: TurnReq) -> dict:
        return agent.turn(
            user_id=req.user_id,
            session_id=req.session_id,
            stance=req.stance,
            mood=req.mood,
            message=req.message,
            opened_hook=req.opened_hook,
            voice=req.voice,
        )

    @app.post("/api/session/end")
    def end_session(req: EndReq) -> dict:
        commitment = agent.wrap_up(user_id=req.user_id, stance=req.stance, mood=req.mood)
        return {
            "session_id": req.session_id,
            "state": "closed",
            "closed_reason": "user_end",
            "commitment": commitment,
        }

    @app.post("/api/session/reset")
    def reset(req: ResetReq) -> dict:
        agent.reset(user_id=req.user_id)
        return {"user_id": req.user_id, "state": "reset"}

    @app.post("/api/voice/roleplay/plan")
    def voice_roleplay_plan(req: VoicePlanReq) -> dict:
        """Return the Voice Live session plan for the counterpart phase.

        This is the SDK-free plan (coaching instructions + voice/VAD config) the frontend uses to
        open the Voice Live WebSocket. Audio streaming itself is browser↔Voice Live; the backend
        owns the coaching policy, grounding, and lifecycle. Reuses the same agent + Work-IQ.
        """
        from voice.voice_live import RolePlaySpec, build_voice_instructions, voice_session_config

        profile = agent.provider.get_week_profile(req.user_id)
        instructions = build_voice_instructions(
            req.stance,
            req.mood,
            week_profile=profile,
            phase="counterpart",
            roleplay=RolePlaySpec(counterpart=req.counterpart, objective=req.objective),
        )
        return {
            "voice_session_id": f"vs-{uuid.uuid4().hex[:8]}",
            "phase": "counterpart",
            "model": os.environ.get("FOUNDRY_VOICE_MODEL", "gpt-realtime"),
            "thread_id": agent.memory.thread_id(req.user_id),
            "config": voice_session_config(instructions),
        }

    return app


app = create_app()
