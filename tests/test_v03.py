import asyncio
import json
import sqlite3
import subprocess
import sys
import time

import httpx
import pytest
import rfc8785
import websockets
from test_protocol import lab
from test_registry import catalog, sha

from duplex.contract import Fault, encode, parse
from duplex.core import Hub
from duplex.follower import follow
from duplex.ledger import verify
from duplex.models import Review
from duplex.mqtt import Bridge
from duplex.registry import Catalog


def mark(row, who="a"):
    return dict(
        conversation_id=row["conversation_id"],
        consumer_id=who,
        seq=row["seq"],
        event_hash=row["event_hash"],
    )


async def test_offset_durable_and_bound(tmp_path, frame):
    p = tmp_path / "state.db"
    h = Hub(p)
    async with h.running():
        h.submit(frame)
        await h.wait("c-01", "m1", 1)
        a, b = h.history("c-01")
        assert b["previous_hash"] == a["event_hash"]
        with pytest.raises(Fault, match="CURSOR_GAP"):
            h.checkpoint(mark(b))
        with pytest.raises(Fault, match="CURSOR_MISMATCH"):
            h.checkpoint(dict(mark(a), event_hash="0" * 64))
        assert not h.checkpoint(mark(a))["duplicate"]
        assert h.checkpoint(mark(a))["duplicate"]
    h.close()
    h = Hub(p)
    assert h.cursor("a", "c-01")["after"] == 1 and h.cursor("b", "c-01")["after"] == 0
    assert h.history("c-01", 1) == [b]
    assert h.checkpoint(mark(b))["after"] == 2
    assert h.checkpoint(mark(a))["after"] == 2
    h.close()


async def test_ws_interruption_and_reconnect(frame):
    async with (
        lab() as (addr, port),
        httpx.AsyncClient(base_url="http://" + addr, trust_env=False) as http,
    ):
        async with websockets.connect("ws://" + addr + "/v1/ws") as ws:
            await ws.send(encode({"conversation_id": "c-01"}))
            await ws.send(encode(frame))
            while True:
                a = parse(await ws.recv())
                if a["type"] == "input":
                    break
            assert (await http.put("/v1/checkpoints", json=mark(a))).json()["after"] == 1
            ws.transport.abort()
        assert (await http.post("/v1/messages", json=frame)).json()["duplicate"]
        rows = []

        async def receive(row):
            rows.append(row["seq"])
            return False

        pos = await follow("a", "c-01", receive, port=addr.split(":")[1])
        assert pos["after"] == 2 and rows == [2]

        async def fail(row):
            raise ValueError("simulated reader crash")

        with pytest.raises(Fault, match="CONSUMER_FAILED"):
            await follow("b", "c-01", fail, port=addr.split(":")[1])
        assert (await http.get("/v1/checkpoints/b/c-01")).json()["after"] == 0


def test_second_writer_is_refused(tmp_path, frame):
    path = tmp_path / "local.db"
    h = Hub(path)
    h.submit(frame)
    with pytest.raises(Fault, match="DATABASE_BUSY"):
        Hub(path)
    assert h.depth == 1
    h.close()
    other = Hub(path)
    other.close()


def test_refuse_v02_without_changes(tmp_path):
    p = tmp_path / "old.db"
    db = sqlite3.connect(p)
    db.execute("create table event (body text)")
    db.close()
    before = p.read_bytes()
    with pytest.raises(Fault, match="LEGACY_OR_UNKNOWN_DATABASE"):
        Hub(p)
    assert p.read_bytes() == before


@pytest.mark.parametrize(
    "sql",
    [
        "update event set body=replace(body,'analyst','tampered') where seq=1",
        "delete from event where seq=1",
        "delete from tip",
        "delete from inbox",
        "update outbox set body='{}'",
    ],
)
def test_detect_damage(tmp_path, frame, sql):
    path = tmp_path / "local.db"
    h = Hub(path, mqtt=True)
    h.submit(frame, mqtt_ack=True)
    h.close()
    db = sqlite3.connect(path)
    with db:
        db.execute(sql)
    db.close()
    with pytest.raises(Fault):
        Hub(path, mqtt=True)


@pytest.mark.parametrize("phase", ["new", "running", "done"])
async def test_crash_in_separate_process(tmp_path, frame, phase):
    path = tmp_path / "process.db"
    # The child creates only its disposable SQLite fixture. Exit without closing the DB.
    child = """import json,sys,os
from duplex.core import Hub
h=Hub(sys.argv[1])
h.submit(json.loads(sys.stdin.read()))
if sys.argv[2]=='running':
    with h.db:h.db.execute("UPDATE inbox SET phase='running'")
if sys.argv[2]=='done':h.finish('c-01','m1',{'fixture':True},'fixture')
os._exit(37)
"""
    r = subprocess.run(
        [sys.executable, "-B", "-c", child, str(path), phase],
        input=encode(frame),
        text=True,
        timeout=8,
    )
    assert r.returncode == 37
    h = Hub(path)
    async with h.running():
        answer = await h.wait("c-01", "m1", 2)
        assert h.height("c-01") == 2 and h.submit(frame)["duplicate"]
        if phase == "running":
            assert answer["code"] == "INTERRUPTED_OUTCOME_UNKNOWN"
        elif phase == "done":
            assert answer["document"] == {"fixture": True}
        else:
            assert answer["document"]["reason"] == "NATIVE_FAILURE"
    h.close()


async def test_ack_spool_survives_restart(tmp_path, frame):
    path = tmp_path / "mqtt.db"
    h = Hub(path, mqtt=True)
    Bridge(h, 9001)
    h.submit(frame, mqtt_ack=True)
    h.close()
    h = Hub(path, mqtt=True)
    with pytest.raises(Fault, match="CONFIG_DRIFT"):
        Bridge(h, 9002)
    Bridge(h, 9001)
    async with h.running():
        await h.wait("c-01", "m1", 1)
        assert h.submit(frame, mqtt_ack=True)["duplicate"]
        rows = [parse(b) for (b,) in h.db.execute("SELECT body FROM outbox ORDER BY id")]
        assert [x["type"] for x in rows] == ["input", "ack", "advice", "ack"]
        assert rows[-1]["duplicate"] and h.height("c-01") == 2
    h.close()
    with pytest.raises(Fault, match="CONFIG_DRIFT"):
        Hub(path, mqtt=False)


def test_atomic_rollback(tmp_path, frame, monkeypatch):
    from duplex import ledger

    h = Hub(tmp_path / "roll.db", mqtt=True)
    enqueue = ledger.enqueue

    def fail(db, body):
        if parse(body)["type"] == "ack":
            raise Fault("TEST_IO")
        enqueue(db, body)

    monkeypatch.setattr(ledger, "enqueue", fail)
    with pytest.raises(Fault, match="TEST_IO"):
        h.submit(frame, mqtt_ack=True)
    assert verify(h.db) == h.depth == h.height("c-01") == 0
    assert not h.db.execute("select * from outbox").fetchall()
    h.close()


@pytest.mark.parametrize("n", [0, 1, 2])
def test_each_file_drift(tmp_path, n):
    files = catalog(tmp_path)
    c = Catalog(*files)
    pin = c.pin
    bound = Catalog(*files, expected_pin=pin)
    assert bound.status() == "PIN_MATCH"
    files[n].write_bytes(files[n].read_bytes() + b" ")
    assert bound.status() == "SOURCE_DRIFT"
    with pytest.raises(Fault, match="PIN_MISMATCH"):
        Catalog(*files, expected_pin=pin)


def test_link_and_expiry(tmp_path):
    p, m, s = catalog(tmp_path)
    link = tmp_path / "linked"
    try:
        link.symlink_to(tmp_path, target_is_directory=True)
    except OSError:
        pytest.skip("link creation unavailable")
    with pytest.raises(Fault, match="SOURCE_UNSUPPORTED"):
        Catalog(link / p.name, m, s)
    with pytest.raises(Fault, match="CATALOG_EXPIRED"):
        Catalog(p, m, s, valid_until=int(time.time()) - 1)


def test_resealed_mutating_poa_refused(tmp_path):
    p, m, s = catalog(tmp_path)
    d = json.loads(p.read_bytes())
    d["entries"][0].update(source_kind="poa-process", effects=["write"])
    p.write_text(json.dumps(d))
    meta = json.loads(m.read_bytes())
    meta.update(artifactSha256=sha(p.read_bytes()), semanticSha256=sha(rfc8785.dumps(d)))
    m.write_text(json.dumps(meta))
    with pytest.raises(Fault, match="NOT_READ_ONLY_POA"):
        Catalog(p, m, s)


async def test_change_during_review(tmp_path, frame):
    p, m, s = catalog(tmp_path)
    cat = Catalog(p, m, s)

    class Change(Review):
        async def run(self, doc, model):
            m.write_bytes(m.read_bytes() + b" ")
            return await super().run(doc, model)

    h = Hub(catalog=cat, review=Change())
    async with h.running():
        bound = dict(frame, registry_id=cat.id, registry_revision=cat.revision)
        h.submit(bound)
        r = await h.wait("c-01", "m1", 1)
        assert r["type"] == "error" and r["code"] == "SOURCE_DRIFT" and "document" not in r
        with pytest.raises(Fault, match="SOURCE_DRIFT"):
            h.submit(dict(bound, message_id="new"))
    h.close()


async def test_auto_reconnect_keeps_committed_offset(frame, monkeypatch):
    async with (
        lab() as (addr, port),
        httpx.AsyncClient(base_url="http://" + addr, trust_env=False) as http,
    ):
        original = websockets.connect
        sockets = []

        def connect(*a, **kw):
            class Client:
                async def __aenter__(self):
                    self.c = original(*a, **kw)
                    ws = await self.c.__aenter__()
                    sockets.append(ws)
                    return ws

                async def __aexit__(self, *args):
                    await self.c.__aexit__(*args)

            return Client()

        monkeypatch.setattr(websockets, "connect", connect)
        await http.post("/v1/messages", json=frame)
        seq = []

        async def receive(row):
            seq.append(row["seq"])
            return len(seq) < 4

        task = asyncio.create_task(
            follow("reader", "c-01", receive, port=addr.split(":")[1], backoff=0.02)
        )
        try:
            async with asyncio.timeout(6):
                while (await http.get("/v1/checkpoints/reader/c-01")).json()["after"] != 2:
                    await asyncio.sleep(0.01)
                sockets[0].transport.abort()
                await http.post("/v1/messages", json=dict(frame, message_id="m2"))
                await task
                assert len(sockets) >= 2 and seq == [1, 2, 3, 4]
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


def test_second_process_is_refused(tmp_path, frame):
    path = tmp_path / "own.db"
    h = Hub(path)
    h.submit(frame)
    try:
        r = subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                """import sys
from duplex.core import Hub
from duplex.contract import Fault
try:Hub(sys.argv[1])
except Fault as e:print(e.code)
""",
                str(path),
            ],
            capture_output=True,
            timeout=8,
            text=True,
        )
        assert r.returncode == 0 and r.stdout.strip() == "DATABASE_BUSY"
        assert h.depth == 1
    finally:
        h.close()


async def test_history_copy_v02(tmp_path, frame):
    from tools.migrate_v02 import migrate

    h = Hub()
    async with h.running():
        h.submit(frame)
        await h.wait("c-01", "m1")
    src = tmp_path / "old.db"
    dest = tmp_path / "new.db"
    db = sqlite3.connect(src)
    db.executescript(
        "CREATE TABLE event(cid,seq,mid,fp,body,queued); CREATE TABLE inbox(n,cid,mid,phase); CREATE TABLE result(cid,mid,answer); CREATE TABLE outbox(id,body);"
    )
    with db:
        for c, n, m, fp, body, q in h.db.execute("SELECT * FROM event"):
            ev = parse(body)
            del ev["previous_hash"], ev["event_hash"]
            db.execute("INSERT INTO event VALUES (?,?,?,?,?,?)", (c, n, m, fp, encode(ev), q))
        db.executemany("INSERT INTO result VALUES (?,?,?)", h.db.execute("SELECT * FROM result"))
        db.execute("INSERT INTO outbox VALUES (1,'pending')")
    db.close()
    with pytest.raises(Fault, match="UNFINISHED_V02"):
        migrate(src, dest)
    assert not dest.exists()
    db = sqlite3.connect(src)
    with db:
        db.execute("DELETE FROM outbox")
    db.close()
    raw = src.read_bytes()
    assert migrate(src, dest)["events"] == 2 and src.read_bytes() == raw
    with pytest.raises(Fault, match="COPY_PATH"):
        migrate(src, dest)
    copy = Hub(dest)
    assert copy.submit(frame)["duplicate"] and copy.depth == 0
    assert copy.history("c-01")[1]["at"] == h.history("c-01")[1]["at"]
    h.close()
    copy.close()


@pytest.mark.parametrize("after_write", [True, False])
async def test_lost_final_checkpoint_ack(monkeypatch, frame, after_write):
    async with (
        lab() as (addr, _),
        httpx.AsyncClient(base_url="http://" + addr, trust_env=False) as http,
    ):
        await http.post("/v1/messages", json=frame)
        original = httpx.AsyncClient.put
        attempts = []

        async def put(self, url, **kw):
            attempts.append(kw["json"].copy())
            if len(attempts) == 1:
                if after_write:
                    sent = await original(self, url, **kw)
                    assert sent.status_code == 200
                raise httpx.ReadTimeout("synthetic checkpoint interruption")
            return await original(self, url, **kw)

        monkeypatch.setattr(httpx.AsyncClient, "put", put)
        seen = []

        async def receive(row):
            seen.append(row["seq"])
            return False

        async with asyncio.timeout(5):
            pos = await follow("viewer", "c-01", receive, port=addr.split(":")[1], backoff=0.01)
        assert pos["after"] == 1 and pos["duplicate"] is after_write
        assert seen == [1] and len(attempts) == 2 and attempts[0] == attempts[1]


async def test_failed_receiver_no_checkpoint(frame):
    async with (
        lab() as (addr, _),
        httpx.AsyncClient(base_url="http://" + addr, trust_env=False) as http,
    ):
        await http.post("/v1/messages", json=frame)

        async def fail(row):
            raise OSError("receiver could not save")

        async with asyncio.timeout(5):
            with pytest.raises(Fault, match="CONSUMER_FAILED"):
                await follow("slow", "c-01", fail, port=addr.split(":")[1])
        assert (await http.get("/v1/checkpoints/slow/c-01")).json()["after"] == 0
