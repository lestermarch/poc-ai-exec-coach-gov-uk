"""Live route smoke: connect to the backend Voice Live bridge WS and confirm the audio session
config is accepted by Azure (expects a 'ready' frame). Requires the backend running locally with
FOUNDRY_VOICE_LIVE_ENDPOINT set and a logged-in dev credential (Cognitive Services User)."""

import asyncio
import json
import sys

import websockets


async def main() -> int:
    uri = "ws://localhost:8000/api/voice/stream"
    async with websockets.connect(uri, max_size=None) as ws:
        await ws.send(json.dumps({
            "stance": "mentor",
            "mood": "balanced",
            "counterpart": "a sceptical SRO",
            "objective": "Practise the opening.",
        }))
        try:
            for _ in range(5):
                raw = await asyncio.wait_for(ws.recv(), timeout=30)
                msg = json.loads(raw)
                print("FRAME:", msg.get("type"), msg.get("phase") or msg.get("message") or "")
                if msg.get("type") == "ready":
                    await ws.send(json.dumps({"type": "stop"}))
                    return 0
                if msg.get("type") == "error":
                    return 2
        except asyncio.TimeoutError:
            print("TIMEOUT")
            return 3
    return 4


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
