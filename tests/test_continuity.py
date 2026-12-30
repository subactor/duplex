import asyncio
from datetime import datetime, timedelta, timezone

import grpc
import pytest
from conftest import ROOT

from duplex import rpc
from duplex.contract import Fault, encode, parse
from duplex.core import Hub
from duplex.models import Review
from duplex.observations import Observation, project


async def test_lost_ack_and_repeat_after_500(frame, tmp_path):
    p = tmp_path / "history.db"
    h = Hub(p)
    async with h.running():
        h.submit(frame)  # pretend the application ACK never arrives
        await h.wait("c-01", "m1", 1)
        for i in range(251):
            msg = dict(frame, message_id="later" + str(i))
            h.submit(msg)
            await h.wait("c-01", msg["message_id"], 2)
    h.close()
    h = Hub(p)
    assert h.height("c-01") == 504
    assert h.submit(frame)["duplicate"] and h.depth == 0
    assert h.history("c-01", 500) == h.history("c-01", 500)
    assert (await h.wait("c-01", "m1", 1))["seq"] == 2
    with pytest.raises(Fault, match="ID_CONFLICT"):
        h.submit(dict(frame, actor_id="new"))
    h.close()


async def test_interruption_after_computation_before_durable_result(frame, tmp_path):
    # Synthetic pause after a pure answer, no external process or command.
    p = tmp_path / "crash.db"
    computed = asyncio.Event()

    class Pause(Review):
        async def run(self, *args):
            result = await super().run(*args)
            computed.set()
            await asyncio.Event().wait()
            return result

    h = Hub(p, review=Pause())
    async with h.running():
        a = h.submit(frame)
        await asyncio.wait_for(computed.wait(), 1)
        assert a["stage"] == "RECORDED" and h.height("c-01") == 1
    h.close()
    h = Hub(p)
    async with h.running():
        ev = await h.wait("c-01", "m1", 1)
        assert ev["code"] == "INTERRUPTED_OUTCOME_UNKNOWN"
        assert ev["verified"] is False
        assert h.submit(frame)["duplicate"] and h.depth == 0
    h.close()


def observations():
    return [
        Observation.model_validate_json(line)
        for line in (ROOT / "examples/nxdo-observations.jsonl").read_text().splitlines()
    ]


def view(rows, age=20):
    return project(
        rows,
        project_id="semcod/nxdo",
        check="OneDev",
        expected_revision="synthetic-pr201",
        now=datetime(2026, 12, 30, 10, 10, tzinfo=timezone.utc) + timedelta(seconds=age),
        ttl_seconds=60,
    )


def test_previous_revision_late_fail():
    a, b = observations()
    assert a.status == "PASS" and b.status == "FAIL" and a.observed_at < b.observed_at
    fresh = view([a, b, a])
    assert fresh == view([b, a])
    assert fresh["status"] == "PASS" and fresh["historical"] == [b.event_id]
    assert fresh["formal_acceptance"] is False
    assert view([b])["status"] == "UNKNOWN"
    assert (
        view([a, a.model_copy(update={"event_id": "other", "status": "FAIL"})])["status"]
        == "CONFLICT"
    )
    with pytest.raises(Fault):
        view([a, a.model_copy(update={"status": "FAIL"})])


async def test_heartbeat_does_not_refresh_observation():
    h = Hub(heartbeat=0.05)
    assert (await anext(h.follow("nxdo")))["type"] == "heartbeat"
    snapshot = view(observations(), age=120)
    assert (snapshot["freshness"], snapshot["status"]) == ("STALE", "UNKNOWN")
    h.close()


async def test_grpc_half_close(frame):
    h = Hub()
    async with h.running():
        server, port = await rpc.serve(h, 0)
        try:
            async with grpc.aio.insecure_channel(f"127.0.0.1:{port}") as ch, asyncio.timeout(4):
                call = rpc.client(ch)()
                await call.write(b'{"conversation_id":"c-01"}')
                await call.write(encode(frame).encode())
                await call.done_writing()
                got = [parse(x) async for x in call]
                assert sorted(e["type"] for e in got) == ["ack", "advice", "input"]
        finally:
            await server.stop(0)
    h.close()


async def test_bounded_outbox(frame):
    h = Hub(capacity=1, mqtt=True)
    async with h.running():
        for i in range(2):
            h.submit(dict(frame, message_id="id" + str(i)))
            await h.wait("c-01", "id" + str(i), 1)
        with pytest.raises(Fault, match="OUTBOX_FULL"):
            h.submit(frame)
        assert h.height("c-01") == 4
    h.close()
