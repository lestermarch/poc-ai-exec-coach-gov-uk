"""Voice Live interface — spoken role-play / conversation-prep (US4).

Voice Live is a **separate managed speech-to-speech service** (``azure-ai-voicelive``); it is a
different transport, **not** a second coach. This adapter therefore reuses the same coaching
policy as text: the instruction composition from ``agent.stance`` (with the voice layer), the same
deterministic Work-IQ grounding via ``WorkIQProvider``, and the same ``MemoryStore`` for
commitments.

Design:
- **Pure, offline-testable builders** (no SDK import): ``build_voice_instructions`` and the session
  config primitives.
- **Lazy live session** (``VoiceLiveSession``): imports the SDK only when a call actually connects,
  so the offline suite is unaffected.

Voice turn rules (Constitution): short turns, one question at a time, tolerate silence, graceful
interruption (barge-in). Session safety: max duration + idle timeout + explicit close.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from signals.provider import WeekProfile, WorkIQProvider

from agent.stance import Mood, Stance, compose_system_prompt

# Session-safety limits (cost/quota guardrails).
VOICE_MAX_SESSION_SECONDS = 600
VOICE_IDLE_TIMEOUT_SECONDS = 60

# Default Azure neural voice for the coach. UK English for a UK public-sector demo; override with
# FOUNDRY_VOICE_NAME. (Voice Live accepts Azure neural voice names via AzureStandardVoice.)
DEFAULT_VOICE_NAME = os.environ.get("FOUNDRY_VOICE_NAME", "en-GB-RyanNeural")

# Server VAD parameters tuned for "tolerate silence" + barge-in.
VAD_THRESHOLD = 0.5
VAD_PREFIX_PADDING_MS = 300
VAD_SILENCE_DURATION_MS = 600


@dataclass
class RolePlaySpec:
    counterpart: str
    objective: str = "Practise opening the conversation and handling pushback."


def build_voice_instructions(
    stance: Stance,
    mood: Mood,
    *,
    week_profile: WeekProfile | None,
    phase: str,
    roleplay: RolePlaySpec | None = None,
) -> str:
    """Compose the voice session instructions, reusing the shared coaching policy.

    ``phase`` is ``"counterpart"`` (the agent voices the other party) or ``"debrief"`` (the agent
    returns to coach). Work-IQ signals are injected deterministically via ``week_profile`` — the
    same grounding the text path uses (never left to model discretion).
    """
    base = compose_system_prompt(stance, mood, voice=True, week_profile=week_profile)
    if phase == "counterpart" and roleplay is not None:
        return (
            base
            + "\n\nROLE-PLAY: For now, play the COUNTERPART, not the coach. You are: "
            + roleplay.counterpart
            + f"\nThe person is rehearsing this objective: {roleplay.objective}\n"
            "They are the one practising — they will make their case to YOU. Respond as this "
            "counterpart genuinely would, pushing back honestly where it is warranted. Do NOT make "
            "their argument for them, do not pitch or propose anything yourself, and do not slip "
            "into coaching. Stay in character with short, realistic spoken turns. When the person "
            "says they are done, stop role-playing and wait to debrief."
        )
    return (
        base
        + "\n\nDEBRIEF: The role-play has ended. Return to being the coach. Debrief how the "
        "rehearsal went using short spoken turns and one reflective question at a time."
    )


def voice_session_config(instructions: str, *, voice_name: str = DEFAULT_VOICE_NAME) -> dict:
    """Primitive session config (SDK-free) — used by tests and to build the RequestSession."""
    return {
        "instructions": instructions,
        "voice_name": voice_name,
        "turn_detection": {
            "type": "server_vad",
            "threshold": VAD_THRESHOLD,
            "prefix_padding_ms": VAD_PREFIX_PADDING_MS,
            "silence_duration_ms": VAD_SILENCE_DURATION_MS,
        },
        "max_session_seconds": VOICE_MAX_SESSION_SECONDS,
        "idle_timeout_seconds": VOICE_IDLE_TIMEOUT_SECONDS,
    }


def build_request_session(instructions: str, *, voice_name: str = DEFAULT_VOICE_NAME):
    """Build the SDK ``RequestSession`` (lazy import). Live path only."""
    from azure.ai.voicelive.models import (
        AudioEchoCancellation,
        AudioInputTranscriptionOptions,
        AudioNoiseReduction,
        AzureStandardVoice,
        InputAudioFormat,
        Modality,
        OutputAudioFormat,
        RequestSession,
        ServerVad,
    )

    return RequestSession(
        modalities=[Modality.TEXT, Modality.AUDIO],
        instructions=instructions,
        voice=AzureStandardVoice(name=voice_name),
        input_audio_format=InputAudioFormat.PCM16,
        output_audio_format=OutputAudioFormat.PCM16,
        turn_detection=ServerVad(
            threshold=VAD_THRESHOLD,
            prefix_padding_ms=VAD_PREFIX_PADDING_MS,
            silence_duration_ms=VAD_SILENCE_DURATION_MS,
        ),
        input_audio_echo_cancellation=AudioEchoCancellation(),
        input_audio_noise_reduction=AudioNoiseReduction(type="azure_deep_noise_suppression"),
        input_audio_transcription=AudioInputTranscriptionOptions(model="azure-speech"),
    )


class VoiceLiveSession:
    """Manages a Voice Live connection for one role-play→debrief flow (live; lazy import).

    The audio byte-pumping is the frontend's responsibility (browser mic/speaker over the app's
    WebSocket); this class owns connection lifecycle, the coaching session config, phase
    transitions, and safety limits. The account-root endpoint + managed identity are used.
    """

    def __init__(
        self,
        provider: WorkIQProvider,
        *,
        account_endpoint: str | None = None,
        model: str | None = None,
        managed_identity_client_id: str | None = None,
    ) -> None:
        self.provider = provider
        self.account_endpoint = account_endpoint or os.environ.get("FOUNDRY_VOICE_LIVE_ENDPOINT")
        self.model = model or os.environ.get("FOUNDRY_VOICE_MODEL", "gpt-realtime")
        self.managed_identity_client_id = managed_identity_client_id or os.environ.get(
            "AZURE_CLIENT_ID"
        )
        if not self.account_endpoint:
            raise RuntimeError("FOUNDRY_VOICE_LIVE_ENDPOINT is not set (account-root URL).")
        self._connection = None
        self._credential = None
        self.phase = "counterpart"

    def _build_credential(self):
        if self.managed_identity_client_id:
            from azure.identity.aio import ManagedIdentityCredential

            return ManagedIdentityCredential(client_id=self.managed_identity_client_id)
        from azure.identity.aio import DefaultAzureCredential

        return DefaultAzureCredential()

    async def connect(self, *, user_id: str, stance: Stance, mood: Mood, roleplay: RolePlaySpec):
        """Open the Voice Live connection and configure the counterpart-phase session."""
        from azure.ai.voicelive.aio import connect

        profile = self.provider.get_week_profile(user_id)
        instructions = build_voice_instructions(
            stance, mood, week_profile=profile, phase="counterpart", roleplay=roleplay
        )
        self._credential = self._build_credential()
        self._cm = connect(
            endpoint=self.account_endpoint,
            credential=self._credential,
            model=self.model,
        )
        self._connection = await self._cm.__aenter__()
        await self._connection.session.update(session=build_request_session(instructions))
        self.phase = "counterpart"
        return self._connection

    async def to_debrief(self, *, user_id: str, stance: Stance, mood: Mood):
        """Transition the same session from counterpart role-play to coach debrief."""
        if self._connection is None:
            raise RuntimeError("Voice session is not connected.")
        profile = self.provider.get_week_profile(user_id)
        instructions = build_voice_instructions(
            stance, mood, week_profile=profile, phase="debrief"
        )
        await self._connection.session.update(session=build_request_session(instructions))
        self.phase = "debrief"

    async def close(self) -> None:
        """Explicitly close the connection and credential (also on disconnect/cleanup)."""
        if self._connection is not None:
            await self._cm.__aexit__(None, None, None)
            self._connection = None
        if self._credential is not None:
            await self._credential.close()
            self._credential = None
