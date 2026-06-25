"""Browser ↔ Azure Voice Live audio bridge (US4 live path).

Transport-agnostic core so it is unit-testable without a real WebSocket or the SDK. The FastAPI
route (``api.app``) adapts a Starlette ``WebSocket`` to the ``send``/``receive`` callables; tests pass
fakes. The bridge reuses the SAME coaching policy as text — ``build_voice_instructions`` (stance +
mood + Work-IQ grounding) and ``build_request_session`` — so voice is a transport, not a second coach.

Browser frame protocol (JSON):
  → from browser:  {"type":"audio","audio":<base64 PCM16 24kHz mono>}
                   {"type":"debrief"}      switch role-play → coach debrief
                   {"type":"stop"}         end the call
  ← to browser:    {"type":"ready","phase":"counterpart"}
                   {"type":"audio","audio":<base64 PCM16>}     assistant speech
                   {"type":"transcript","role":"coach"|"user","text":...}
                   {"type":"speech_started"}                   user barge-in (flush playback)
                   {"type":"phase","phase":"debrief"}
                   {"type":"error","message":...} | {"type":"done"}
"""

from __future__ import annotations

import asyncio
import base64
import os
from typing import Awaitable, Callable

from signals.provider import WorkIQProvider

from agent.stance import Mood, Stance
from voice.voice_live import (
    VOICE_MAX_SESSION_SECONDS,
    RolePlaySpec,
    build_request_session,
    build_voice_instructions,
)

SendFn = Callable[[dict], Awaitable[None]]
RecvFn = Callable[[], Awaitable[dict | None]]


def _default_credential():
    """Managed identity in production (AZURE_CLIENT_ID); DefaultAzureCredential locally — keyless."""
    client_id = os.environ.get("AZURE_CLIENT_ID")
    if client_id:
        from azure.identity.aio import ManagedIdentityCredential

        return ManagedIdentityCredential(client_id=client_id)
    from azure.identity.aio import DefaultAzureCredential

    return DefaultAzureCredential()


def _default_connect(*, endpoint: str, credential, model: str):
    from azure.ai.voicelive.aio import connect

    return connect(endpoint=endpoint, credential=credential, model=model)


async def voice_bridge(
    *,
    send: SendFn,
    receive: RecvFn,
    provider: WorkIQProvider,
    user_id: str,
    stance: Stance,
    mood: Mood,
    roleplay: RolePlaySpec,
    endpoint: str | None = None,
    model: str | None = None,
    credential=None,
    connect_fn=None,
    max_seconds: int = VOICE_MAX_SESSION_SECONDS,
) -> None:
    """Bridge one browser audio stream to a Voice Live role-play→debrief session.

    Pumps two directions concurrently until the browser stops, the connection ends, or the
    safety ceiling (``max_seconds``) is hit. Always tears the Voice Live connection down.
    """
    endpoint = endpoint or os.environ.get("FOUNDRY_VOICE_LIVE_ENDPOINT")
    model = model or os.environ.get("FOUNDRY_VOICE_MODEL", "gpt-realtime")
    if not endpoint:
        await send({"type": "error", "message": "Voice is not configured on this environment."})
        return

    credential = credential or _default_credential()
    connect_fn = connect_fn or _default_connect

    # Import the typed server events lazily (SDK only present when the voice extra is installed).
    from azure.ai.voicelive.models import (
        ServerEventConversationItemInputAudioTranscriptionCompleted,
        ServerEventError,
        ServerEventInputAudioBufferSpeechStarted,
        ServerEventResponseAudioDelta,
        ServerEventResponseAudioTranscriptDelta,
    )

    profile = provider.get_week_profile(user_id)
    instructions = build_voice_instructions(
        stance, mood, week_profile=profile, phase="counterpart", roleplay=roleplay
    )

    cm = connect_fn(endpoint=endpoint, credential=credential, model=model)
    connection = await cm.__aenter__()
    try:
        await connection.session.update(session=build_request_session(instructions))
        await send({"type": "ready", "phase": "counterpart"})

        async def inbound() -> None:
            while True:
                msg = await receive()
                if msg is None:
                    return
                mtype = msg.get("type")
                if mtype == "audio":
                    audio = msg.get("audio")
                    if audio:
                        await connection.input_audio_buffer.append(audio=audio)
                elif mtype == "debrief":
                    debrief = build_voice_instructions(
                        stance, mood, week_profile=profile, phase="debrief"
                    )
                    await connection.session.update(session=build_request_session(debrief))
                    await send({"type": "phase", "phase": "debrief"})
                    # Coach opens the debrief rather than waiting in silence.
                    await connection.response.create(
                        additional_instructions=(
                            "Begin the debrief as the coach: acknowledge the rehearsal in one short "
                            "spoken sentence and ask one reflective question."
                        )
                    )
                elif mtype == "stop":
                    return

        async def outbound() -> None:
            # Make the agent speak FIRST: open the role-play in character rather than waiting for
            # the user (server VAD would otherwise sit silent until the person speaks).
            await connection.response.create(
                additional_instructions=(
                    "Open the role-play in character as the counterpart you were told to play. In one "
                    "short spoken sentence, acknowledge they have come to speak with you and invite "
                    "THEM to make their case. You are the person being persuaded — do not pitch or "
                    "propose anything yourself."
                )
            )
            async for event in connection:
                if isinstance(event, ServerEventResponseAudioDelta):
                    # The SDK decodes the audio delta to raw bytes; re-encode to base64 for JSON
                    # transport to the browser (PCM16 24kHz mono).
                    delta = event.delta
                    if isinstance(delta, (bytes, bytearray, memoryview)):
                        delta = base64.b64encode(bytes(delta)).decode("ascii")
                    await send({"type": "audio", "audio": delta})
                elif isinstance(event, ServerEventResponseAudioTranscriptDelta):
                    await send(
                        {"type": "transcript", "role": "coach", "text": event.delta,
                         "item_id": getattr(event, "item_id", None)}
                    )
                elif isinstance(event, ServerEventConversationItemInputAudioTranscriptionCompleted):
                    await send(
                        {"type": "transcript", "role": "user", "text": event.transcript,
                         "final": True, "item_id": getattr(event, "item_id", None)}
                    )
                elif isinstance(event, ServerEventInputAudioBufferSpeechStarted):
                    # User started speaking — tell the browser to flush queued playback (barge-in).
                    await send({"type": "speech_started"})
                elif isinstance(event, ServerEventError):
                    await send({"type": "error", "message": str(getattr(event, "error", "voice error"))})

        tasks = [asyncio.create_task(inbound()), asyncio.create_task(outbound())]
        try:
            _, pending = await asyncio.wait(
                tasks, timeout=max_seconds, return_when=asyncio.FIRST_COMPLETED
            )
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
        await send({"type": "done"})
    finally:
        await cm.__aexit__(None, None, None)
        close = getattr(credential, "close", None)
        if close is not None:
            try:
                await close()
            except Exception:
                pass
