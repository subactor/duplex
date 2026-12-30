"""Loopback-only concurrency experiment. Temporary synthetic data and no model."""

import asyncio
import json
import logging
import math
import socket
import tempfile
import time
from pathlib import Path

import httpx
import uvicorn

from duplex.api import create
from duplex.core import Hub
from duplex.follower import follow

ROOT = Path(__file__).resolve().parents[1]


async def probe(path):
    hub = Hub(path, heartbeat=1)
    app = create(hub, rpc_port=0)
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    server = uvicorn.Server(
        uvicorn.Config(app, access_log=False, log_level="error", ws="websockets-sansio")
    )
    t = asyncio.create_task(server.serve(sockets=[sock]))
    result = []
    try:
        async with (
            asyncio.timeout(90),
            httpx.AsyncClient(
                base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=20
            ) as c,
        ):
            while not server.started:
                if t.done():
                    await t
                    raise RuntimeError("no test server")
                await asyncio.sleep(0.01)
            frame = json.loads((ROOT / "examples/request.json").read_bytes())
            frame["document"] = (ROOT / "profile/fixtures/mix-40000.md").read_text(encoding="utf-8")
            for transport in ("ws", "grpc"):
                for clients in (1, 8, 32):
                    cid = f"{transport}-{clients}"
                    awaitable = await c.post("/v1/messages", json=dict(frame, conversation_id=cid))
                    awaitable.raise_for_status()
                    await hub.wait(cid, "m1")

                    async def one(idx, *, cid=cid, transport=transport):
                        rows = []

                        async def accept(row):
                            rows.append(row["seq"])
                            return row["seq"] < 2

                        start = time.perf_counter()
                        pos = await follow(
                            "reader-" + str(idx),
                            cid,
                            accept,
                            port=port,
                            grpc_port=app.state.grpc_port if transport == "grpc" else None,
                        )
                        if rows != [1, 2] or pos["after"] != 2:
                            raise ValueError("unexpected delivery")
                        return (time.perf_counter() - start) * 1000

                    start = time.perf_counter()
                    samples = sorted(await asyncio.gather(*(one(i) for i in range(clients))))
                    result.append(
                        dict(
                            transport=transport,
                            clients=clients,
                            delivered=clients * 2,
                            elapsed_ms=round((time.perf_counter() - start) * 1000, 2),
                            p95_ms=round(samples[math.ceil(0.95 * clients) - 1], 2),
                            samples_ms=[round(x, 3) for x in samples],
                        )
                    )
    finally:
        server.should_exit = True
        await t
        sock.close()
        hub.close()
    return dict(
        scope="1 batch per cell, synthetic 40000-byte Markdown, committed input + result per reader incl. setup, REST verification and PUT, SQLite WAL, loopback only",
        results=result,
    )


if __name__ == "__main__":
    logging.disable(logging.INFO)
    with tempfile.TemporaryDirectory() as d:
        print(json.dumps(asyncio.run(probe(Path(d) / "ledger.db")), indent=2))
