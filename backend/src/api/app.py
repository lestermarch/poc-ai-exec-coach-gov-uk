"""Thin backend-for-frontend (BFF) for the Executive Coaching Agent POC.

The BFF is the only component that talks to Foundry and holds credentials. Identity comes from the
``current_user`` seam — client-supplied user ids are ignored (feature 006). It runs fully offline
using the deterministic ``EchoLLMClient`` + in-memory store (no Foundry/Cosmos needed); set the
Foundry/Cosmos env vars to switch to the live clients.

There is ONE coaching agent behind all endpoints (Constitution Principle V).
"""

from __future__ import annotations

import asyncio
import os
import uuid

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from agent.coach_agent import SessionNotFound, get_coach_agent
from agent.current_user import current_user
from agent.llm_client import EchoLLMClient
from agent.stance import Mood, Stance
from signals.mock_provider import MockWorkIQProvider


# `user_id` is accepted for backward-compat with existing clients but IGNORED — identity is derived
# server-side from `current_user`. `session_id` is an opaque handle, always looked up under the user.
class StartReq(BaseModel):
    user_id: str | None = None
    stance: Stance = Stance.MENTOR
    mood: Mood = Mood.BALANCED
    modality: str = "text"


class TurnReq(BaseModel):
    user_id: str | None = None
    session_id: str
    stance: Stance
    mood: Mood
    message: str
    opened_hook: str | None = None
    voice: bool = False


class EndReq(BaseModel):
    user_id: str | None = None
    session_id: str
    stance: Stance = Stance.MENTOR
    mood: Mood = Mood.BALANCED
    capture_commitment: bool = True


class ResetReq(BaseModel):
    user_id: str | None = None


class VoicePlanReq(BaseModel):
    user_id: str | None = None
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
        return agent.start_session(stance=req.stance, mood=req.mood)

    @app.post("/api/coach/turn")
    def coach_turn(req: TurnReq) -> dict:
        try:
            return agent.turn(
                session_id=req.session_id,
                stance=req.stance,
                mood=req.mood,
                message=req.message,
                opened_hook=req.opened_hook,
                voice=req.voice,
            )
        except SessionNotFound:
            raise HTTPException(status_code=404, detail="session not found")

    @app.post("/api/session/end")
    def end_session(req: EndReq) -> dict:
        try:
            result = agent.end_session(
                session_id=req.session_id,
                stance=req.stance,
                mood=req.mood,
                capture_commitment=req.capture_commitment,
            )
        except SessionNotFound:
            raise HTTPException(status_code=404, detail="session not found")
        return {
            "session_id": req.session_id,
            "state": "closed",
            "closed_reason": "user_end",
            "captured_commitment": result["captured_commitment"],
            "commitment": result["commitment"],
        }

    @app.post("/api/session/reset")
    def reset(req: ResetReq) -> dict:
        agent.reset()
        return {"state": "reset"}

    @app.get("/api/sessions")
    def list_sessions() -> dict:
        return {"sessions": agent.list_sessions()}

    @app.get("/api/sessions/{session_id}")
    def get_session(session_id: str) -> dict:
        detail = agent.get_session_detail(session_id)
        if detail is None:
            raise HTTPException(status_code=404, detail="session not found")
        return detail

    @app.get("/api/sessions/{session_id}/themes")
    def session_themes(session_id: str) -> dict:
        """Emerging themes + coaching-arc phase for the side panel (best-effort)."""
        return {
            "themes": agent.extract_themes(session_id=session_id),
            "phase": agent.infer_phase(session_id=session_id),
        }

    @app.get("/api/actions")
    def list_actions() -> dict:
        return {"actions": agent.list_actions()}

    @app.post("/api/actions/{action_id}/done")
    def mark_action_done(action_id: str) -> dict:
        result = agent.mark_action_done(action_id)
        if result is None:
            raise HTTPException(status_code=404, detail="action not found")
        return result

    @app.get("/api/signals/week-profile")
    def week_profile() -> dict:
        """Return the (mocked) Work-IQ week profile for the dashboard to render as hooks.

        Surfaced as reflective conversation hooks (question dominant, number de-emphasised) — never
        a bare readout (Constitution I). Data comes via the provider boundary (swap for real later).
        """
        profile = agent.provider.get_week_profile(current_user().user_id)
        if profile is None:
            return {"available": False}
        return {
            "available": True,
            "meeting_count": profile.meeting_count,
            "meeting_fragmentation": profile.meeting_fragmentation,
            "focus_blocks_60min_plus": profile.focus_blocks_60min_plus,
            "time_balance": profile.time_balance,
            "recurring_attendees": profile.recurring_attendees,
            "after_hours_load": profile.after_hours_load,
            "accepted_vs_declined_ratio": profile.accepted_vs_declined_ratio,
        }

    @app.post("/api/voice/roleplay/plan")
    def voice_roleplay_plan(req: VoicePlanReq) -> dict:
        """Return the Voice Live session plan for the counterpart phase (system prompt stays here)."""
        from voice.voice_live import RolePlaySpec, build_voice_instructions, voice_session_config

        profile = agent.provider.get_week_profile(current_user().user_id)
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
            "config": voice_session_config(instructions),
        }

    @app.websocket("/api/voice/stream")
    async def voice_stream(ws: WebSocket) -> None:
        """Live Voice Live bridge. First frame is the session config; the rest is the audio stream.

        The frontend relays this from the browser (the backend is internal-only). The coaching
        system prompt is composed server-side here and never sent to the client.
        """
        from voice.bridge import voice_bridge
        from voice.voice_live import RolePlaySpec

        await ws.accept()
        try:
            cfg = await ws.receive_json()
        except (WebSocketDisconnect, Exception):
            await _safe_close(ws)
            return

        try:
            stance = Stance(cfg.get("stance", "mentor"))
            mood = Mood(cfg.get("mood", "balanced"))
        except ValueError:
            await ws.send_json({"type": "error", "message": "invalid stance/mood"})
            await _safe_close(ws)
            return

        roleplay = RolePlaySpec(
            counterpart=cfg.get("counterpart") or "a challenging but fair senior stakeholder",
            objective=cfg.get("objective")
            or "Practise opening the conversation and handling pushback.",
        )

        # Serialize sends: two bridge tasks may emit concurrently and Starlette WS sends must not race.
        send_lock = asyncio.Lock()

        async def send(obj: dict) -> None:
            async with send_lock:
                await ws.send_json(obj)

        async def receive() -> dict | None:
            try:
                return await ws.receive_json()
            except (WebSocketDisconnect, Exception):
                return None

        try:
            await voice_bridge(
                send=send,
                receive=receive,
                provider=agent.provider,
                user_id=current_user().user_id,
                stance=stance,
                mood=mood,
                roleplay=roleplay,
            )
        except WebSocketDisconnect:
            pass
        except Exception as exc:  # never leak a stack trace to the socket
            try:
                await send({"type": "error", "message": f"voice bridge error: {exc}"})
            except Exception:
                pass
        finally:
            await _safe_close(ws)

    return app


async def _safe_close(ws: WebSocket) -> None:
    try:
        await ws.close()
    except Exception:
        pass


app = create_app()
