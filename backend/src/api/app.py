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

    return app


app = create_app()
