"""Throwaway connectivity smoke test for Azure Voice Live (keyless).

Proves the backend can: open a Voice Live WebSocket with a token credential, configure a session,
and get the realtime model to respond. Text modality only (no audio plumbing here).

Run: python scripts/voice_smoke.py
Env: FOUNDRY_VOICE_LIVE_ENDPOINT (account root), FOUNDRY_VOICE_MODEL (default gpt-realtime).
"""

import asyncio
import os
import sys


async def main() -> int:
    endpoint = os.environ.get("FOUNDRY_VOICE_LIVE_ENDPOINT")
    if not endpoint:
        print("Set FOUNDRY_VOICE_LIVE_ENDPOINT (the Foundry account-root URL).", file=sys.stderr)
        return 2
    model = os.environ.get("FOUNDRY_VOICE_MODEL", "gpt-realtime")

    from azure.identity.aio import DefaultAzureCredential
    from azure.ai.voicelive.aio import connect
    from azure.ai.voicelive.models import Modality, RequestSession

    cred = DefaultAzureCredential()
    print(f"connecting endpoint={endpoint} model={model} ...", flush=True)
    async with connect(endpoint=endpoint, credential=cred, model=model) as conn:
        print("CONNECTED", flush=True)
        await conn.session.update(
            session=RequestSession(
                modalities=[Modality.TEXT],
                instructions="You are a connectivity test. Reply with exactly one short sentence.",
            )
        )
        text = []
        got_response = False

        async def pump():
            nonlocal got_response
            async for event in conn:
                etype = getattr(event, "type", None)
                etype = getattr(etype, "value", etype)
                if etype == "session.updated":
                    await conn.response.create(additional_instructions="Say a one-sentence hello.")
                elif etype in ("response.text.delta", "response.output_text.delta"):
                    text.append(getattr(event, "delta", ""))
                elif etype == "response.done":
                    got_response = True
                    return
                elif etype == "error":
                    print("SERVER ERROR:", getattr(event, "error", event), flush=True)
                    return

        try:
            await asyncio.wait_for(pump(), timeout=30)
        except asyncio.TimeoutError:
            print("TIMEOUT waiting for response", flush=True)

        print("RESPONSE_TEXT:", "".join(text).strip() or "(no text deltas)", flush=True)
        print("RESULT:", "OK" if got_response else "INCOMPLETE", flush=True)
    await cred.close()
    return 0 if got_response else 2


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
