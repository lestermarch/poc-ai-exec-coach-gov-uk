"""Unit tests for the Voice Live bridge core — fakes for send/receive and the SDK connection.

No network, no SDK connect: a coordinated fake connection yields typed events and records the audio
we 'append'. Coordination (an ``events_done`` flag) keeps ordering deterministic so the tests are
fast and not flaky. Verifies the browser frame protocol and the role-play→debrief switch.
"""

from __future__ import annotations

import asyncio

import pytest

from agent.stance import Mood, Stance
from signals.mock_provider import MockWorkIQProvider
from voice.bridge import voice_bridge
from voice.voice_live import RolePlaySpec

# Skip if the voice SDK is absent (the bridge imports typed events from it).
pytest.importorskip("azure.ai.voicelive.models")

from azure.ai.voicelive.models import (  # noqa: E402
    ServerEventResponseAudioDelta,
    ServerEventResponseAudioTranscriptDelta,
)


class _FakeAudioBuffer:
    def __init__(self) -> None:
        self.appended: list[str] = []

    async def append(self, *, audio: str) -> None:
        self.appended.append(audio)


class _FakeSession:
    def __init__(self) -> None:
        self.updates = 0

    async def update(self, *, session) -> None:  # noqa: ANN001
        self.updates += 1


class _FakeResponse:
    def __init__(self) -> None:
        self.creates = 0

    async def create(self, *, response=None, event_id=None, additional_instructions=None) -> None:  # noqa: ANN001
        self.creates += 1


class _FakeConnection:
    """Emits a coach audio delta + transcript, signals ``events_done``, then idles until cancelled."""

    def __init__(self) -> None:
        self.session = _FakeSession()
        self.response = _FakeResponse()
        self.input_audio_buffer = _FakeAudioBuffer()
        self.events_done = asyncio.Event()

    async def __aiter__(self):
        yield ServerEventResponseAudioDelta(
            delta="QUJD", item_id="i", response_id="r", output_index=0, content_index=0
        )
        yield ServerEventResponseAudioTranscriptDelta(
            delta="Hello there", item_id="i", response_id="r", output_index=0, content_index=0
        )
        self.events_done.set()
        await asyncio.Event().wait()  # block until the bridge cancels us


class _FakeCM:
    def __init__(self, conn) -> None:
        self._conn = conn

    async def __aenter__(self):
        return self._conn

    async def __aexit__(self, *a) -> None:
        return None


def _connect_fn_factory(conn):
    def _connect(*, endpoint, credential, model):  # noqa: ANN001
        return _FakeCM(conn)

    return _connect


def _run_bridge(conn, inbound_messages, *, endpoint="wss://example/"):
    """Drive the bridge: deliver ``inbound_messages`` in order, the last *after* the connection has
    emitted its events (so ordering is deterministic), then return the list of frames sent out."""
    sent: list[dict] = []
    queue = list(inbound_messages)

    async def send(obj):
        sent.append(obj)

    async def receive():
        if len(queue) > 1:
            return queue.pop(0)
        # Final message is the hang-up: wait until the connection has emitted its events first.
        await conn.events_done.wait()
        return queue.pop(0) if queue else None

    async def run():
        await voice_bridge(
            send=send,
            receive=receive,
            provider=MockWorkIQProvider(),
            user_id="demo-user-1",
            stance=Stance.MENTOR,
            mood=Mood.BALANCED,
            roleplay=RolePlaySpec(counterpart="a sceptical SRO"),
            endpoint=endpoint,
            model="gpt-realtime",
            credential=object(),
            connect_fn=_connect_fn_factory(conn),
            max_seconds=5,
        )

    asyncio.run(run())
    return sent


def test_bridge_streams_audio_and_transcript_then_stops():
    conn = _FakeConnection()
    sent = _run_bridge(conn, [{"type": "audio", "audio": "QUJD"}, {"type": "stop"}])

    types = [m["type"] for m in sent]
    assert "ready" in types
    assert {"type": "audio", "audio": "QUJD"} in sent
    assert any(m["type"] == "transcript" and m["role"] == "coach" for m in sent)
    assert types[-1] == "done"
    assert conn.input_audio_buffer.appended == ["QUJD"]  # mic chunk forwarded to Voice Live
    assert conn.response.creates >= 1  # agent opens the role-play first


def test_bridge_debrief_switches_phase():
    conn = _FakeConnection()
    sent = _run_bridge(conn, [{"type": "debrief"}, {"type": "stop"}])

    assert {"type": "phase", "phase": "debrief"} in sent
    assert conn.session.updates >= 2  # counterpart config + debrief reconfig
    assert conn.response.creates >= 2  # role-play open + debrief open


def test_bridge_no_endpoint_errors():
    conn = _FakeConnection()
    sent = _run_bridge(conn, [{"type": "stop"}], endpoint="")
    assert sent and sent[0]["type"] == "error"
