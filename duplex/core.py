"""Single local process, replayable dialogue ledger. No action dispatcher."""

import asyncio
import contextlib
from datetime import datetime, timezone

from . import ledger
from .contract import (
    LIMIT,
    Cursor,
    Document,
    Fault,
    Frame,
    Lookup,
    digest,
    document,
    encode,
    parse,
    wire,
)
from .models import Review


def utc():
    return datetime.now(timezone.utc).isoformat()


def problem(e):
    return {"type": "error", "code": e.code if isinstance(e, Fault) else "INVALID_FRAME"}


def check_cursor(cid, after=0):
    return Cursor(conversation_id=cid, after=after)


class Hub:
    def __init__(
        self,
        path=":memory:",
        review=None,
        capacity=128,
        workers=2,
        heartbeat=15,
        timeout=12,
        mqtt=False,
        catalog=None,
    ):
        if not (
            1 <= capacity <= 10000
            and 1 <= workers <= 32
            and 0.05 <= heartbeat <= 3600
            and timeout > 0
        ):
            raise ValueError("invalid limits")
        self.path = str(path)
        self.db = ledger.open_db(path)
        self.signal = asyncio.Event()
        self.review = review or Review()
        self.capacity = capacity
        self.workers = workers
        self.heartbeat = heartbeat
        self.timeout = timeout
        self.mqtt = mqtt
        self.catalog = catalog
        self.pool = []
        sel = self.review.selector
        try:
            ledger.bind(
                self.db,
                "profile",
                {
                    "profile": "0.3",
                    **(
                        {"catalog_checker": "process-envelope-v1"}
                        if getattr(catalog, "root", None)
                        else {}
                    ),
                    "catalog": getattr(catalog, "pin", None),
                    "external_pin": getattr(catalog, "external_pin", None),
                    "valid_until": getattr(catalog, "valid_until", None),
                    "selector": getattr(sel, "model", None),
                    "endpoint": getattr(sel, "url", None),
                    "mqtt": mqtt,
                },
            )
        except BaseException:
            self.db.close()
            raise

    def checkpoint(self, data):
        return ledger.commit(self.db, data)

    def cursor(self, consumer, cid):
        return ledger.read_cursor(self.db, consumer, cid)

    def pulse(self):
        old = self.signal
        self.signal = asyncio.Event()
        old.set()

    @property
    def depth(self):
        return self.db.execute("SELECT COUNT(*) FROM inbox").fetchone()[0]

    def height(self, cid):
        return self.db.execute(
            "SELECT COALESCE(MAX(seq),0) FROM event WHERE cid=?", (cid,)
        ).fetchone()[0]

    def get(self, cid, mid):
        r = self.db.execute(
            "SELECT body,fp FROM event WHERE cid=? AND mid=?", (cid, mid)
        ).fetchone()
        return ledger.checked(*r) if r else None

    def history(self, cid, after=0, limit=20):
        check_cursor(cid, after)
        if after > self.height(cid):
            raise Fault("CURSOR_AHEAD")
        return [
            ledger.checked(*r)
            for r in self.db.execute(
                "SELECT body,fp FROM event WHERE cid=? AND seq>? ORDER BY seq LIMIT ?",
                (cid, after, max(1, min(50, limit))),
            )
        ]

    def append(self, event, fp, queued, *, original_time=None):
        c = event["conversation_id"]
        event.update(at=original_time or utc(), seq=self.height(c) + 1, verified=False)
        ledger.seal(self.db, event, fp)
        raw = encode(event)
        if len(raw.encode()) > LIMIT:
            raise Fault("TOO_LARGE")
        self.db.execute(
            "INSERT INTO event VALUES (?,?,?,?,?,?)",
            (c, event["seq"], event["message_id"], fp, raw, queued),
        )
        if self.mqtt:
            ledger.enqueue(self.db, raw)

    def submit(self, data, *, mqtt_ack=False):
        if mqtt_ack and not self.mqtt:
            raise Fault("OUTBOX_DISABLED")
        if len(encode(data).encode()) > LIMIT:
            raise Fault("TOO_LARGE")
        f = Frame.model_validate(data)
        cid = f.conversation_id
        mid = f.message_id
        fp = digest(encode(wire(f)))
        hit = self.db.execute(
            "SELECT fp,seq FROM event WHERE cid=? AND mid=?", (cid, mid)
        ).fetchone()
        if hit:
            # No repeat acknowledgement for damaged history.
            prior = self.get(cid, mid)
            if prior is None or prior["seq"] != hit[1] or prior["type"] != "input":
                raise Fault("HISTORY_DRIFT")
            if self.catalog:
                self.catalog.verify(wire(f))
            if hit[0] != fp:
                raise Fault("ID_CONFLICT")
            ack = self.receipt(cid, mid, hit[1], True)
            if mqtt_ack:
                with self.db:
                    if (
                        self.db.execute("SELECT count(*) FROM outbox").fetchone()[0]
                        >= self.capacity * 4
                    ):
                        raise Fault("OUTBOX_FULL")
                    ledger.enqueue(self.db, encode(ack))
                self.pulse()
            return ack
        identity = (f.project, f.registry_id, f.registry_revision)
        first = self.db.execute("SELECT body FROM event WHERE cid=? AND seq=1", (cid,)).fetchone()
        if first:
            prior = parse(first[0])
            if identity != tuple(prior[k] for k in ("project", "registry_id", "registry_revision")):
                raise Fault("REGISTRY_CONFLICT")
        if f.reply_to and not self.get(cid, f.reply_to):
            raise Fault("PARENT_UNKNOWN")
        if self.depth >= self.capacity:
            raise Fault("QUEUE_FULL")
        if (
            self.mqtt
            and self.db.execute("SELECT count(*) FROM outbox").fetchone()[0] >= self.capacity * 4
        ):
            raise Fault("OUTBOX_FULL")
        doc, src = document(f.document)
        ev = wire(f)
        if isinstance(doc, Lookup) != (f.model == "registry-lookup"):
            raise Fault("PROFILE_MISMATCH")
        if isinstance(doc, Lookup) and self.catalog is None:
            raise Fault("CATALOG_REQUIRED")
        if self.catalog:
            self.catalog.verify(ev)
        ev.update(document=wire(doc), type="input", source=src, execution_authority=False)
        with self.db:
            self.append(ev, fp, 1)
            self.db.execute("INSERT INTO inbox(cid,mid,phase) VALUES (?,?,'new')", (cid, mid))
            ack = self.receipt(cid, mid, ev["seq"], False)
            if mqtt_ack:
                ledger.enqueue(self.db, encode(ack))
        self.pulse()
        return ack

    def receipt(self, cid, mid, seq, duplicate):
        return {
            "type": "ack",
            "stage": "RECORDED",
            "storage": "memory" if self.path == ":memory:" else "sqlite",
            "conversation_id": cid,
            "message_id": mid,
            "seq": seq,
            "duplicate": duplicate,
        }

    def finish(self, cid, mid, out, backend, error=None):
        src = self.get(cid, mid)
        event = {
            k: src[k]
            for k in ("conversation_id", "registry_id", "registry_revision", "project", "version")
        }
        event.update(
            message_id="srv:" + str(src["seq"]),
            reply_to=mid,
            actor_id="registry-harness",
            type="error" if error else "advice",
            model=backend,
            execution_authority=False,
            source_digest=src["source"]["digest"],
        )
        if not error and self.catalog:
            try:
                self.catalog.verify(src)
            except Fault as e:
                error = e.code
        if error:
            event["type"] = "error"
            event["code"] = error
        else:
            event["document"] = out
        with self.db:
            self.append(event, "", 0)
            self.db.execute("INSERT INTO result VALUES (?,?,?)", (cid, mid, event["message_id"]))
            self.db.execute("DELETE FROM inbox WHERE cid=? AND mid=?", (cid, mid))
        self.pulse()

    async def worker(self):
        while True:
            changed = self.signal
            row = self.db.execute("""SELECT n,cid,mid FROM inbox a WHERE phase='new'
             AND NOT EXISTS (SELECT 1 FROM inbox b WHERE b.cid=a.cid AND b.n<a.n)
             ORDER BY n LIMIT 1""").fetchone()
            if not row:
                await changed.wait()
                continue
            n, cid, mid = row
            with self.db:
                self.db.execute("UPDATE inbox SET phase='running' WHERE n=?", (n,))
            evt = self.get(cid, mid)
            try:
                if self.catalog:
                    self.catalog.verify(evt)
                if evt["model"] == "registry-lookup":
                    if not self.catalog:
                        raise Fault("CATALOG_REQUIRED")
                    answer = self.catalog.rank(Lookup.model_validate(evt["document"]))
                    self.finish(cid, mid, answer, "registry-lookup")
                    await asyncio.sleep(0)
                    continue
                doc = Document.model_validate(evt["document"])
                out, backend = await asyncio.wait_for(
                    self.review.run(doc, evt["model"]), self.timeout
                )
            except TimeoutError:
                self.finish(cid, mid, None, evt["model"], "MODEL_TIMEOUT")
            except Exception as e:
                self.finish(
                    cid,
                    mid,
                    None,
                    evt["model"],
                    e.code if isinstance(e, Fault) else "MODEL_UNAVAILABLE",
                )
            else:
                self.finish(cid, mid, out, backend)

    async def wait(self, cid, mid, timeout=30):
        async with asyncio.timeout(timeout):
            while True:
                changed = self.signal
                r = self.db.execute(
                    "SELECT answer FROM result WHERE cid=? AND mid=?", (cid, mid)
                ).fetchone()
                if r:
                    return self.get(cid, r[0])
                await changed.wait()

    async def follow(self, cid, after=0):
        loop = asyncio.get_running_loop()
        deadline = loop.time() + self.heartbeat
        while True:
            changed = self.signal
            items = self.history(cid, after)
            if items:
                for ev in items:
                    after = ev["seq"]
                    yield ev
                deadline = loop.time() + self.heartbeat
                continue
            try:
                await asyncio.wait_for(changed.wait(), max(0.0001, deadline - loop.time()))
            except TimeoutError:
                deadline = loop.time() + self.heartbeat
                yield {
                    "type": "heartbeat",
                    "at": utc(),
                    "conversation_id": cid,
                    "after": after,
                    "queue_depth": self.depth,
                }

    @contextlib.asynccontextmanager
    async def running(self):
        if self.pool:
            raise RuntimeError("already started")
        for c, m in self.db.execute("SELECT cid,mid FROM inbox WHERE phase='running'").fetchall():
            self.finish(c, m, None, "recovery", "INTERRUPTED_OUTCOME_UNKNOWN")
        self.pool = [asyncio.create_task(self.worker()) for _ in range(self.workers)]
        try:
            yield self
        finally:
            for t in self.pool:
                t.cancel()
            await asyncio.gather(*self.pool, return_exceptions=True)
            self.pool = []

    def close(self):
        self.db.close()


async def stream(hub, receive, send):
    """First envelope is a cursor. Reader and writer run independently."""
    try:
        cur = Cursor.model_validate(parse(await receive()))
        if cur.after > hub.height(cur.conversation_id):
            raise Fault("CURSOR_AHEAD")
    except (ValueError, TypeError) as e:
        await send(problem(e))
        return
    lock = asyncio.Lock()

    async def emit(ev):
        async with lock:
            await send(ev)

    sent = cur.after
    progress = asyncio.Event()

    async def inbound():
        last = None
        while True:
            try:
                raw = await receive()
            except EOFError:
                if last:
                    answer = await hub.wait(cur.conversation_id, last, timeout=60)
                    while sent < answer["seq"]:
                        progress.clear()
                        await progress.wait()
                return
            try:
                data = parse(raw)
                if data.get("conversation_id") != cur.conversation_id:
                    raise Fault("WRONG_STREAM")
                ack = hub.submit(data)
                if not ack["duplicate"]:
                    last = ack["message_id"]
            except (TypeError, ValueError) as e:
                ack = problem(e)
            await emit(ack)

    async def outbound():
        nonlocal sent
        async for ev in hub.follow(cur.conversation_id, cur.after):
            await emit(ev)
            if "seq" in ev:
                sent = ev["seq"]
                progress.set()

    tasks = [asyncio.create_task(f()) for f in (inbound, outbound)]
    try:
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for t in done:
            t.result()
    finally:
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
