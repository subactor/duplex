import asyncio
import socket
import uuid

import paho.mqtt.client as paho
import pytest
from amqtt.broker import Broker

from duplex.contract import encode, parse
from duplex.core import Hub
from duplex.mqtt import PREFIX, Bridge


@pytest.mark.parametrize("ws", [True, False])
@pytest.mark.parametrize("recover", [True, False])
async def test_loopback_mqtt(ws, frame, tmp_path, recover):
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    broker = Broker(
        {
            "listeners": {"default": {"type": "ws" if ws else "tcp", "bind": f"127.0.0.1:{port}"}},
            "plugins": {
                "amqtt.plugins.authentication.AnonymousAuthPlugin": {"allow_anonymous": True}
            },
        }
    )
    path = tmp_path / "spool.db"
    if recover:
        # No broker yet. Feed a synthetic frame directly at the application boundary.
        offline = Hub(path, mqtt=True)
        bridge = Bridge(offline, port, ws=ws, v5=False)
        async with offline.running(), bridge.running():
            offline.submit(frame, mqtt_ack=True)
            await offline.wait("c-01", "m1", 2)
            assert not bridge.ready.is_set()
            assert offline.db.execute("SELECT COUNT(*) FROM outbox").fetchone()[0] == 3
        offline.close()
    await broker.start()
    h = Hub(path, mqtt=True)
    b = Bridge(h, port, ws=ws, v5=False)
    drained = asyncio.Event()
    ready = asyncio.Event()
    incoming = asyncio.Queue()
    loop = asyncio.get_running_loop()
    client = paho.Client(
        paho.CallbackAPIVersion.VERSION2,
        client_id=uuid.uuid4().hex,
        transport="websockets" if ws else "tcp",
        protocol=paho.MQTTv311,
    )
    client.on_connect = lambda c, *_: c.subscribe(
        [(PREFIX + "/c-01/out", 1), (PREFIX + "/c-01/ack", 1)]
    )
    client.on_subscribe = lambda *_: loop.call_soon_threadsafe(ready.set)
    client.on_unsubscribe = lambda *_: loop.call_soon_threadsafe(drained.set)
    client.on_message = lambda c, u, m: loop.call_soon_threadsafe(
        incoming.put_nowait, parse(m.payload)
    )
    try:
        async with asyncio.timeout(12), h.running():
            client.connect_async("127.0.0.1", port)
            client.loop_start()
            await ready.wait()
            async with b.running():
                await b.ready.wait()
                if not recover:
                    client.publish(PREFIX + "/c-01/in", encode(frame), qos=1)
                assert (await incoming.get())["type"] == "input"
                ack = await incoming.get()
                assert ack["type"] == "ack" and ack["stage"] == "RECORDED"
                assert (await incoming.get())["document"]["reason"] == "NATIVE_FAILURE"
                while h.db.execute("SELECT count(*) FROM outbox").fetchone()[0]:
                    await asyncio.sleep(0.01)
                # Broker responds to UNSUBSCRIBE only after the QoS 1 consumer PUBACK on this connection.
                client.unsubscribe([PREFIX + "/c-01/out", PREFIX + "/c-01/ack"])
                await drained.wait()
    finally:
        client.disconnect()
        await asyncio.to_thread(client.loop_stop)
        await broker.shutdown()
        h.close()
