"""Run with a dedicated local MQTT 3.1.1 development broker supporting WS."""

import argparse
import json
import threading
import uuid
from pathlib import Path

import paho.mqtt.client as paho

from duplex.mqtt import PREFIX


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, default=9001)
    args = p.parse_args()
    q = json.loads(Path("examples/request.json").read_bytes())
    cid = q["conversation_id"] = "mqtt-" + uuid.uuid4().hex
    prefix = PREFIX + "/" + cid + "/"
    done = threading.Event()
    client = paho.Client(
        paho.CallbackAPIVersion.VERSION2,
        client_id=cid,
        transport="websockets",
        protocol=paho.MQTTv311,
    )
    client.ws_set_options(path="/mqtt")

    def connect(c, u, flags, reason, props):
        c.subscribe([(prefix + "out", 1), (prefix + "ack", 1)])

    def subscribed(c, *_):
        c.publish(prefix + "in", json.dumps(q), qos=1, retain=False)

    def incoming(c, u, msg):
        row = json.loads(msg.payload)
        print(msg.topic, row["type"], row.get("seq"), row.get("code"))
        if row["type"] in ("advice", "error"):
            done.set()

    client.on_connect = connect
    client.on_subscribe = subscribed
    client.on_message = incoming
    client.connect("127.0.0.1", args.port)
    client.loop_start()
    try:
        if not done.wait(timeout=20):
            raise TimeoutError("No result. Check /health and conversation cursor: " + cid)
    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()
