"""End-to-end relay smoke: browser -> frontend /voice/stream relay -> backend -> Azure Voice Live.

Establishes a session (stance/mood) via HTTP to get the cookie the relay requires, then opens the
WS through the FRONTEND and asserts a 'ready' frame comes back (the full path works minus a real mic).
"""

import asyncio
import json
import sys

import requests
import websockets

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:3000"
WS_BASE = BASE.replace("http", "ws", 1)


def make_session() -> str:
    s = requests.Session()
    s.post(f"{BASE}/", data={"stance": "challenge"}, allow_redirects=True)
    s.post(f"{BASE}/check-in", data={"mood": "overloaded"}, allow_redirects=True)
    return "; ".join(f"{c.name}={c.value}" for c in s.cookies)


async def main() -> int:
    cookie = make_session()
    if "=" not in cookie:
        print("no session cookie")
        return 5
    uri = f"{WS_BASE}/voice/stream"
    async with websockets.connect(uri, additional_headers={"Cookie": cookie}, max_size=None) as ws:
        await ws.send(json.dumps({"type": "start", "counterpart": "a sceptical SRO"}))
        ready = False
        audio_frames = 0
        transcript = []
        deadline = asyncio.get_event_loop().time() + 25
        try:
            while asyncio.get_event_loop().time() < deadline:
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=25))
                t = msg.get("type")
                if t == "ready":
                    ready = True
                elif t == "audio":
                    audio_frames += 1
                elif t == "transcript" and msg.get("role") == "coach":
                    transcript.append(msg.get("text", ""))
                elif t == "error":
                    print("ERROR:", msg.get("message"))
                    return 2
                # The agent should OPEN unprompted — stop once we have proof it spoke first.
                if ready and audio_frames > 3 and transcript:
                    break
        except asyncio.TimeoutError:
            print("TIMEOUT")
        await ws.send(json.dumps({"type": "stop"}))
        print(f"ready={ready} audio_frames={audio_frames} coach_opened={''.join(transcript)[:120]!r}")
        return 0 if (ready and audio_frames > 0 and transcript) else 3
    return 4


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
