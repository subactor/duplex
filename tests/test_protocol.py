import asyncio
import contextlib
import socket

import grpc
import httpx
import uvicorn
import websockets
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from openai import AsyncOpenAI

from duplex import rpc
from duplex.api import create
from duplex.contract import encode, parse
from duplex.core import Hub


@contextlib.asynccontextmanager
async def lab():
    h = Hub(heartbeat=2)
    app = create(h, rpc_port=0)
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    url = "127.0.0.1:" + str(s.getsockname()[1])
    server = uvicorn.Server(
        uvicorn.Config(app, access_log=False, log_level="error", ws="websockets-sansio")
    )
    t = asyncio.create_task(server.serve(sockets=[s]))
    try:
        async with asyncio.timeout(12):
            while not server.started:
                if t.done():
                    await t
                    raise RuntimeError("failed start")
                await asyncio.sleep(0.01)
            yield url, app.state.grpc_port
    finally:
        server.should_exit = True
        await t
        s.close()
        h.close()


async def test_ws_grpc_rest_duplex(frame):
    async with (
        lab() as (addr, port),
        websockets.connect("ws://" + addr + "/v1/ws") as ws,
        grpc.aio.insecure_channel(f"127.0.0.1:{port}") as ch,
        httpx.AsyncClient(base_url="http://" + addr, trust_env=False) as http,
    ):
        rpc_call = rpc.client(ch)()
        start = encode({"conversation_id": "c-01", "after": 0})
        await ws.send(start)
        await rpc_call.write(start.encode())
        await ws.send(encode(frame))
        pair = [parse(await rpc_call.read()) for _ in range(2)]
        assert [e["type"] for e in pair] == ["input", "advice"]
        events = [parse(await ws.recv()) for _ in range(3)]
        assert sorted(e["type"] for e in events) == ["ack", "advice", "input"]
        await rpc_call.write(
            encode(
                dict(
                    frame,
                    kind="reply",
                    message_id="m2",
                    reply_to=pair[1]["message_id"],
                    actor_id="peer",
                )
            ).encode()
        )
        assert parse(await ws.recv())["seq"] == 3
        assert parse(await ws.recv())["reply_to"] == "m2"
        assert (await http.get("/v1/conversations/c-01/events?after=2")).json()["events"][1][
            "seq"
        ] == 4
        assert (await http.post("/v1/messages", json=frame)).json()["duplicate"]
        assert (
            await http.post("/v1/messages", json=dict(frame, actor_id="other"))
        ).status_code == 409
        rpc_call.cancel()


async def test_openai_sdk(frame):
    async with (
        lab() as (addr, _),
        AsyncOpenAI(
            http_client=httpx.AsyncClient(trust_env=False),
            base_url="http://" + addr + "/v1",
            api_key="local",
            max_retries=0,
        ) as client,
    ):
        assert len((await client.models.list()).data) == 2
        kwargs = dict(model="registry-auto", messages=[{"role": "user", "content": encode(frame)}])
        r = await client.chat.completions.create(**kwargs)
        assert parse(r.choices[0].message.content)["document"]["reason"] == "NATIVE_FAILURE"
        st = await client.chat.completions.create(**kwargs, stream=True)
        s = "".join([c.choices[0].delta.content or "" async for c in st])
        assert parse(s)["seq"] == 2


async def test_mcp(frame):
    async with (
        lab() as (addr, _),
        httpx.AsyncClient(trust_env=False) as hx,
        streamable_http_client(
            "http://" + addr + "/mcp/",
            http_client=hx,
        ) as (r, w, _),
        ClientSession(r, w) as c,
    ):
        negotiated = await c.initialize()
        assert negotiated.protocolVersion == "2025-11-25"
        assert {t.name for t in (await c.list_tools()).tools} == {
            "registry_submit",
            "registry_read",
        }
        out = await c.call_tool("registry_submit", {"frame_json": encode(frame)})
        assert not out.isError
        r = await c.call_tool("registry_read", {"conversation_id": "c-01"})
        assert "NATIVE_FAILURE" in str(r.content)
