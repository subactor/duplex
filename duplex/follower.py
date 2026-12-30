"""Resumable read-only dialogue client. Consumer callbacks must be idempotent."""

import asyncio
import contextlib

import grpc
import httpx
import websockets
from websockets.exceptions import ConnectionClosed

from . import rpc
from .contract import Fault, digest, encode, parse
from .ledger import Reader


@contextlib.asynccontextmanager
async def connector(host, grpc_port):
    if grpc_port is None:
        async with websockets.connect("ws://" + host + "/v1/ws", proxy=None, open_timeout=8) as ws:
            yield ws
    else:
        async with grpc.aio.insecure_channel(
            f"127.0.0.1:{int(grpc_port)}", options=[("grpc.enable_http_proxy", 0)]
        ) as ch:
            call = rpc.client(ch)()

            class Stream:
                async def send(self, s):
                    await asyncio.wait_for(call.write(s.encode()), 8)

                async def recv(self):
                    data = await call.read()
                    if data is grpc.aio.EOF:
                        raise ConnectionResetError()
                    return data

            try:
                yield Stream()
            finally:
                call.cancel()


async def follow(
    consumer,
    conversation,
    accept,
    *,
    port=8018,
    grpc_port=None,
    idle=45.0,
    backoff=0.25,
    max_backoff=8.0,
):
    """Stop when accept(event) returns False. Never acknowledge a failed callback."""
    ids = Reader(consumer_id=consumer, conversation_id=conversation)
    if not 0 < backoff <= max_backoff or idle <= 0:
        raise ValueError("timers")
    host = f"127.0.0.1:{int(port)}"
    delay = backoff
    floor = None
    async with httpx.AsyncClient(base_url="http://" + host, trust_env=False, timeout=10) as client:

        async def record(commit):
            ack = await client.put("/v1/checkpoints", json=commit)
            pos = ack.raise_for_status().json()
            if (pos["after"], pos["event_hash"]) != (commit["seq"], commit["event_hash"]):
                raise Fault("CONSUMER_CONFLICT")
            return pos

        pending = None
        while True:
            try:
                if pending is not None:
                    # An interrupted PUT may have committed. Retry exactly that receipt,
                    # without replaying the consumer's callback while this process lives.
                    commit, more = pending
                    pos = await record(commit)
                    floor = pos
                    pending = None
                    if more is False:
                        return pos
                reply = await client.get(f"/v1/checkpoints/{ids.consumer_id}/{ids.conversation_id}")
                pos = reply.raise_for_status().json()
                if floor and (pos["after"], pos["event_hash"]) != (
                    floor["after"],
                    floor["event_hash"],
                ):
                    raise Fault("CONSUMER_POSITION_CHANGED")
                floor = pos
                async with connector(host, grpc_port) as ws:
                    await ws.send(encode({"conversation_id": conversation, "after": pos["after"]}))
                    while True:
                        row = parse(await asyncio.wait_for(ws.recv(), idle))
                        if row.get("type") == "heartbeat":
                            continue
                        if "seq" not in row:
                            raise Fault(row.get("code", "UNEXPECTED_FRAME"))
                        if (
                            row["conversation_id"] != conversation
                            or row["seq"] != pos["after"] + 1
                            or row["previous_hash"] != pos["event_hash"]
                        ):
                            raise Fault("CHAIN_MISMATCH")
                        proof = await client.get(
                            f"/v1/conversations/{conversation}/proof/{row['seq']}"
                        )
                        proof = proof.raise_for_status().json()
                        if proof["event_hash"] != row["event_hash"] or proof[
                            "body_sha256"
                        ] != digest(encode(row)):
                            raise Fault("WIRE_DRIFT")
                        commit = {
                            "consumer_id": consumer,
                            "conversation_id": conversation,
                            "seq": row["seq"],
                            "event_hash": row["event_hash"],
                        }
                        try:
                            more = await accept(row)
                        except Exception as exc:
                            raise Fault("CONSUMER_FAILED") from exc
                        pending = (commit, more)
                        pos = await record(commit)
                        floor = pos
                        pending = None
                        delay = backoff
                        if more is False:
                            return pos
            except grpc.aio.AioRpcError as exc:
                if exc.code() not in (
                    grpc.StatusCode.UNAVAILABLE,
                    grpc.StatusCode.CANCELLED,
                    grpc.StatusCode.DEADLINE_EXCEEDED,
                ):
                    raise
                await asyncio.sleep(delay)
                delay = min(2 * delay, max_backoff)
            except (ConnectionClosed, httpx.TransportError, OSError, TimeoutError):
                await asyncio.sleep(delay)
                delay = min(2 * delay, max_backoff)
