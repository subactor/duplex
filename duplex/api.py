import contextlib
import time
import uuid

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, StreamingResponse
from mcp.server.fastmcp import FastMCP
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import rpc
from .contract import LIMIT, Fault, digest, encode, parse
from .core import problem, stream
from .origin import OriginPolicy


def make_mcp(hub):
    mcp = FastMCP(
        "registry-duplex", stateless_http=True, json_response=True, streamable_http_path="/"
    )

    @mcp.tool()
    async def registry_submit(frame_json: str) -> dict:
        """Queue a versioned evidence question or reply, never an action."""
        try:
            return hub.submit(parse(frame_json))
        except (ValueError, TypeError) as exc:
            return problem(exc)

    @mcp.tool()
    async def registry_read(conversation_id: str, after: int = 0) -> dict:
        """Read at most 5 events in a local dialogue, cursor excluded."""
        try:
            return {"events": hub.history(conversation_id, after, 5)}
        except (ValueError, TypeError) as exc:
            return problem(exc)

    return mcp


async def read(req):
    buf = bytearray()
    async for b in req.stream():
        if len(buf) + len(b) > LIMIT:
            raise Fault("TOO_LARGE")
        buf.extend(b)
    return parse(bytes(buf))


def create(hub, rpc_port=None, bridge=None, vault=None, origin_policy=None):
    policy = origin_policy or OriginPolicy.from_env()
    mcp = make_mcp(hub)
    sub = mcp.streamable_http_app()

    @contextlib.asynccontextmanager
    async def lifetime(app):
        async with contextlib.AsyncExitStack() as stack:
            await stack.enter_async_context(hub.running())
            await stack.enter_async_context(mcp.session_manager.run())
            if rpc_port is not None:
                server, app.state.grpc_port = await rpc.serve(hub, rpc_port)
                stack.push_async_callback(server.stop, 0)
            if bridge:
                await stack.enter_async_context(bridge.running())
            yield

    app = FastAPI(title="Registry Duplex • local lab", version="0.11.0", lifespan=lifetime)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(policy.trusted_hosts))

    @app.middleware("http")
    async def local_only(req, call_next):
        client_host = req.client.host if req.client else None
        if req.headers.get("origin") and not policy.origin_allowed(
            req.headers, req.url.scheme, client_host
        ):
            return JSONResponse({"code": "ORIGIN_DENIED"}, status_code=403)
        return await call_next(req)

    @app.exception_handler(ValueError)
    async def err(req, e):
        body = problem(e)
        status = {
            "LIVE_DRIFT": 409,
            "LIVE_PROFILE_DRIFT": 409,
            "LIVE_CURSOR": 409,
            "LIVE_CONFLICT": 409,
            "LIVE_BINDING": 409,
            "LIVE_FULL": 429,
            "RTC_BINDING": 409,
            "CURSOR_MISMATCH": 409,
            "URN_NOT_FOUND": 404,
            "ARTIFACT_DRIFT": 409,
            "VIEW_DRIFT": 409,
            "EXTRA_DRIFT": 409,
            "CURSOR_GAP": 409,
            "SOURCE_DRIFT": 409,
            "CATALOG_EXPIRED": 409,
            "ID_CONFLICT": 409,
            "REGISTRY_CONFLICT": 409,
            "QUEUE_FULL": 429,
            "OUTBOX_FULL": 429,
            "TOO_LARGE": 413,
        }.get(body["code"], 422)
        return JSONResponse(body, status_code=status)

    @app.get("/health")
    async def health():
        return {
            "store_version": 3,
            "publisher_alive": (not bridge.publisher.done())
            if bridge and hasattr(bridge, "publisher")
            else None,
            "registry_integrity": hub.catalog.status() if hub.catalog else "UNBOUND",
            "workers_alive": sum(not t.done() for t in hub.pool),
            "depth": hub.depth,
            "outbox": hub.db.execute("SELECT count(*) FROM outbox").fetchone()[0],
            "mqtt_ready": bridge.ready.is_set() if bridge else None,
            "catalog": {"registry_id": hub.catalog.id, "registry_revision": hub.catalog.revision}
            if hub.catalog
            else None,
            "selector": hub.review.selector.model if hub.review.selector else None,
            "heartbeat_s": hub.heartbeat,
            "execution_authority": False,
        }

    if vault is not None:
        from fastapi.responses import Response

        from .artifacts import CSP

        @app.post("/v1/conversations/{cid}/views/{seq}")
        async def projection(cid: str, seq: int):
            return vault.save(hub, cid, seq)

        @app.get("/v1/artifacts/{urn}")
        async def artifact(urn: str):
            media, body = vault.resolve(hub, urn)
            return Response(
                body,
                media_type=media,
                headers={
                    "Content-Security-Policy": CSP,
                    "X-Content-Type-Options": "nosniff",
                    "Cache-Control": "no-store",
                },
            )

    @app.post("/v1/observations/{profile}")
    async def summarize(profile: str, request: Request):
        from .d1 import agent_state

        return agent_state(profile, await read(request))

    @app.get("/v1/conversations/{cid}/proof/{seq}")
    async def proof(cid: str, seq: int):
        data = hub.history(cid, seq - 1, 1)
        if not data:
            raise HTTPException(404, "Unknown event")
        e = data[0]
        return dict(event_hash=e["event_hash"], body_sha256=digest(encode(e)))

    @app.get("/v1/history-anchor")
    async def history_anchor():
        from .proof import anchor

        return anchor(hub)

    @app.get("/v1/conversations/{cid}/d1/{mid}")
    async def candidate_request(cid: str, mid: str):
        from .d1 import packet

        return packet(hub, cid, mid)

    @app.post("/v1/conversations/{cid}/d1/{mid}/compare")
    async def candidate_response(cid: str, mid: str, request: Request):
        from .d1 import observe

        return observe(hub, cid, mid, await read(request))

    @app.put("/v1/checkpoints")
    async def checkpoint(request: Request):
        return hub.checkpoint(await read(request))

    @app.get("/v1/checkpoints/{consumer}/{cid}")
    async def checkpoint_read(consumer: str, cid: str):
        return hub.cursor(consumer, cid)

    @app.post("/v1/messages", status_code=202)
    async def send(request: Request):
        return hub.submit(await read(request))

    @app.get("/v1/conversations/{cid}/events")
    async def history(cid: str, after: int = 0):
        return {"events": hub.history(cid, after)}

    @app.websocket("/v1/ws")
    async def ws(socket: WebSocket):
        client_host = socket.client.host if socket.client else None
        if socket.headers.get("origin") and not policy.origin_allowed(
            socket.headers, socket.url.scheme, client_host
        ):
            await socket.close(code=1008)
            return
        await socket.accept()
        try:
            await stream(hub, socket.receive_text, socket.send_json)
            await socket.close()
        except (WebSocketDisconnect, EOFError):
            pass

    @app.get("/v1/models")
    async def models():
        return {
            "object": "list",
            "data": [
                {"id": k, "object": "model", "owned_by": "local-lab", "created": 0}
                for k in (
                    ["registry-auto", "registry-rules"]
                    + (["registry-lookup"] if hub.catalog else [])
                )
            ],
        }

    @app.post("/v1/chat/completions")
    async def chat(request: Request):
        data = await read(request)
        if set(data) - {"model", "messages", "stream", "temperature", "response_format"}:
            raise Fault("UNSUPPORTED_PARAMETER")
        msgs = data.get("messages")
        if (
            not isinstance(msgs, list)
            or not msgs
            or not isinstance(msgs[-1], dict)
            or msgs[-1].get("role") != "user"
            or not isinstance(msgs[-1].get("content"), str)
        ):
            raise Fault("FRAME_IN_LAST_USER_CONTENT_REQUIRED")
        if (
            data.get("stream", False) not in (True, False)
            or data.get("temperature", 0) != 0
            or data.get("response_format", {"type": "json_object"}) != {"type": "json_object"}
        ):
            raise Fault("UNSUPPORTED_PARAMETER")
        frame = parse(msgs[-1]["content"])
        if "model" in frame and frame["model"] != data.get("model"):
            raise Fault("MODEL_CONFLICT")
        frame["model"] = data.get("model")
        ack = hub.submit(frame)
        try:
            result = await hub.wait(ack["conversation_id"], ack["message_id"])
        except TimeoutError:
            raise HTTPException(504, "Use events cursor; do not change message_id") from None
        if result["type"] == "error":
            raise HTTPException(503, result["code"])
        meta = {
            "id": "chatcmpl-" + uuid.uuid4().hex,
            "created": int(time.time()),
            "model": frame["model"],
        }
        message = {"role": "assistant", "content": encode(result)}
        if not data.get("stream"):
            return {
                **meta,
                "object": "chat.completion",
                "choices": [{"index": 0, "message": message, "finish_reason": "stop"}],
            }

        async def sse():
            for delta, finish in [(message, None), ({}, "stop")]:
                yield (
                    "data: "
                    + encode(
                        {
                            **meta,
                            "object": "chat.completion.chunk",
                            "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
                        }
                    )
                    + "\n\n"
                )
            yield "data: [DONE]\n\n"

        return StreamingResponse(sse(), media_type="text/event-stream")

    app.mount("/mcp", sub)
    return app
