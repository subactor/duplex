"""Run from the root after starting the local harness. No external traffic."""

import asyncio
import json
import uuid
from pathlib import Path

import httpx
import websockets


async def main():
    frame = json.loads(Path("examples/request.json").read_text(encoding="utf-8"))
    cid = frame["conversation_id"] = "demo-" + uuid.uuid4().hex[:12]
    async with (
        websockets.connect("ws://127.0.0.1:8018/v1/ws") as ws,
        httpx.AsyncClient(trust_env=False) as http,
    ):
        await ws.send(json.dumps(dict(conversation_id=cid, after=0)))
        await ws.send(json.dumps(frame))
        count = 0
        async with asyncio.timeout(30):
            async for msg in ws:
                event = json.loads(msg)
                print(
                    event["type"],
                    event.get("seq"),
                    event.get("reply_to"),
                    event.get("document", {}).get("reason"),
                )
                if event["type"] == "error":
                    raise RuntimeError(event)
                if event["type"] == "advice":
                    count += 1
                    if count == 2:
                        break
                    reply = dict(
                        frame,
                        kind="reply",
                        message_id="m2",
                        reply_to=event["message_id"],
                        actor_id="reviewer",
                    )
                    reply["document"] = frame["document"].replace(
                        '"state":"FAIL"', '"state":"HOLD"'
                    )
                    r = await http.post("http://127.0.0.1:8018/v1/messages", json=reply)
                    r.raise_for_status()


if __name__ == "__main__":
    asyncio.run(main())
