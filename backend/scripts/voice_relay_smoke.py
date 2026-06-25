"""End-to-end relay smoke: browser -> frontend /voice/stream relay -> backend -> Azure Voice Live.

Establishes a session (stance/mood) via HTTP to get the cookie the relay requires, then opens the
WS through the FRONTEND and asserts a 'ready' frame comes back (the full path works minus a real mic).
"""

import asyncio
import json
import sys

import requests
import websockets


def make_session() -> str:
    s = requests.Session()
    s.post("http://localhost:3000/", data={"stance": "challenge"}, allow_redirects=True)
    s.post("http://localhost:3000/check-in", data={"mood": "overloaded"}, allow_redirects=True)
    return "; ".join(f"{c.name}={c.value}" for c in s.cookies)


async def main() -> int:
    cookie = make_session()
    if "connect.sid" not in cookie and "=" not in cookie:
        print("no session cookie")
        return 5
    uri = "ws://localhost:3000/voice/stream"
    async with websockets.connect(uri, additional_headers={"Cookie": cookie}, max_size=None) as ws:
        await ws.send(json.dumps({"type": "start", "counterpart": "a sceptical SRO"}))
        try:
            for _ in range(6):
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=30))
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
