"""Local MQTT bridge. One process owns the SQLite outbox."""

import asyncio
import contextlib

import paho.mqtt.client as paho

from . import ledger
from .contract import Fault, digest, encode, parse
from .core import problem

PREFIX = "lab/registry/v1"


class Bridge:
    def __init__(self, hub, port, ws=True, v5=False, path="/mqtt", client_id="dsl-lab-dev"):
        self.hub = hub
        ledger.bind(
            hub.db,
            "mqtt_destination",
            {
                "host": "127.0.0.1",
                "port": port,
                "ws": ws,
                "path": path,
                "v5": v5,
                "client_id": client_id,
            },
        )
        self.port = port
        self.ready = asyncio.Event()
        self.client = paho.Client(
            paho.CallbackAPIVersion.VERSION2,
            client_id=client_id,
            transport="websockets" if ws else "tcp",
            protocol=paho.MQTTv5 if v5 else paho.MQTTv311,
            manual_ack=True,
        )
        if ws:
            self.client.ws_set_options(path=path)
        self.client.max_queued_messages_set(64)
        self.client.on_connect = self.connected
        self.client.on_subscribe = self.subscribed
        self.client.on_disconnect = self.disconnected
        self.client.on_message = self.received

    def connected(self, client, userdata, flags, reason, props):
        if not reason.is_failure:
            client.subscribe(PREFIX + "/+/in", qos=1)

    def subscribed(self, client, userdata, mid, reasons, props):
        if reasons and not any(r.is_failure for r in reasons):
            self.loop.call_soon_threadsafe(self.ready.set)

    def disconnected(self, *_):
        self.loop.call_soon_threadsafe(self.ready.clear)

    def ingest(self, msg):
        try:
            if msg.retain:
                raise Fault("RETAINED_INPUT")
            if msg.qos != 1:
                raise Fault("QOS_ONE_REQUIRED")
            f = parse(msg.payload)
            if msg.topic != PREFIX + "/" + str(f.get("conversation_id")) + "/in":
                raise Fault("WRONG_STREAM")
            self.hub.submit(f, mqtt_ack=True)
        except (ValueError, TypeError) as e:
            ack = problem(e)
            self.client.publish(msg.topic[:-2] + "ack", encode(ack), qos=1, retain=False)
        if msg.qos > 0:
            self.client.ack(msg.mid, msg.qos)

    def received(self, client, userdata, msg):
        self.loop.call_soon_threadsafe(self.ingest, msg)

    async def publish(self):
        while True:
            await self.ready.wait()
            sig = self.hub.signal
            row = self.hub.db.execute(
                "SELECT id,body,tag FROM outbox ORDER BY id LIMIT 1"
            ).fetchone()
            if not row:
                await sig.wait()
                continue
            n, raw, tag = row
            if digest(raw) != tag:
                raise Fault("OUTBOX_DRIFT")
            cid = parse(raw)["conversation_id"]
            info = self.client.publish(
                PREFIX + "/" + cid + ("/ack" if parse(raw)["type"] == "ack" else "/out"),
                raw,
                qos=1,
                retain=False,
            )
            try:
                await asyncio.to_thread(info.wait_for_publish, 4)
                if info.is_published():
                    with self.hub.db:
                        self.hub.db.execute("DELETE FROM outbox WHERE id=?", (n,))
                    continue
            except (ValueError, RuntimeError):
                pass
            await asyncio.sleep(0.5)

    @contextlib.asynccontextmanager
    async def running(self):
        if not self.hub.mqtt:
            raise RuntimeError("outbox disabled")
        self.loop = asyncio.get_running_loop()
        self.client.connect_async("127.0.0.1", self.port, keepalive=30)
        self.client.loop_start()
        task = asyncio.create_task(self.publish())
        self.publisher = task
        try:
            yield self
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            self.client.disconnect()
            await asyncio.to_thread(self.client.loop_stop)
