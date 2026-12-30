"""Opt-in local profile. No documents, images or transcripts enter the event log."""
import asyncio
import time
from pathlib import Path

from fastapi import Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, Response
from starlette.requests import ClientDisconnect

from duplex.contract import Fault, parse
from duplex.origin import OriginPolicy
from . import documents, speech


def denied(code,status):
    return JSONResponse({"code":code,"verified":False,"execution_authority":False},status)


def local(headers, *, scheme="http", client_host=None, policy=None):
    active = policy or OriginPolicy.from_env()
    return active.origin_allowed(headers, scheme, client_host, require_origin=True)


async def upload(req,limit):
    result=bytearray()
    async for b in req.stream():
        if len(result)+len(b)>limit:
            raise documents.DocumentError("SIZE")
        result.extend(b)
    return bytes(result)


def install(app,static,policy=None):
    admission=asyncio.Semaphore(2)

    @app.get("/studio/media")
    async def media_page():
        return static("media.html","text/html")

    @app.get("/studio/media.js")
    async def media_js():
        return static("media.js","application/javascript")

    @app.get("/studio/media.css")
    async def media_css():
        return static("media.css","text/css")

    @app.get("/studio/quality.js")
    async def quality_js():
        return static("quality.js","application/javascript")

    @app.get("/studio/pcm.js")
    async def media_worklet():
        return static("pcm.js","application/javascript")

    @app.get("/studio/media/sample/{item}")
    async def sample(item:str):
        items={"card.png":"image/png","speech.wav":"audio/wav","card.pdf":"application/pdf"}
        if item not in items:
            return denied("NO_SAMPLE",404)
        path=Path("/opt/duplex-fixtures")/item
        if not path.is_file():
            return denied("FIXTURE_NOT_INSTALLED",404)
        return Response(path.read_bytes(),media_type=items[item])

    @app.post("/studio/media/analyze")
    async def analyze(request:Request,page:int=1):
        h=request.headers
        client_host=request.client.host if request.client else None
        if not local(h,scheme=request.url.scheme,client_host=client_host,policy=policy) or h.get("x-duplex-input") not in ("document","camera","silhouettes"):
            return denied("LOCAL_INPUT_REQUIRED",403)
        if h.get("x-duplex-consent")!="once":
            return denied("NO_CONSENT",403)
        kind=h.get("content-type","").split(";")[0]
        frame=h["x-duplex-input"]!="document"
        if kind not in (("image/jpeg",) if frame else ("application/pdf","image/png","image/jpeg")):
            return denied("FORMAT",415)
        if admission.locked():
            return denied("BUSY",429)
        try:
            async with admission:
                raw=await asyncio.wait_for(upload(request,documents.MAX_FRAME if frame else documents.MAX_FILE),10)
                if h["x-duplex-input"]=="silhouettes":
                    return await asyncio.to_thread(documents.silhouettes,raw)
                return await asyncio.to_thread(documents.analyze,raw,kind,page,wait=0 if frame else 2)
        except documents.DocumentError as e:
            return denied(str(e),{"BUSY":429,"SIZE":413,"TIMEOUT":504,"ENGINE_UNAVAILABLE":503}.get(str(e),422))
        except ClientDisconnect:
            return denied("CLIENT_DISCONNECTED",400)
        except asyncio.TimeoutError:
            return denied("INPUT_TIMEOUT",408)

    @app.websocket("/studio/media/speech")
    async def speech_ws(ws:WebSocket):
        client_host=ws.client.host if ws.client else None
        if not local(ws.headers,scheme=ws.url.scheme,client_host=client_host,policy=policy) or ws.headers.get("sec-websocket-protocol")!="duplex.audio.v1":
            await ws.close(code=1008)
            return
        if not speech.LOCK.acquire(blocking=False):
            await ws.accept(subprotocol="duplex.audio.v1")
            await ws.close(code=1013,reason="STT_BUSY")
            return
        try:
            await ws.accept(subprotocol="duplex.audio.v1")
            data=await asyncio.wait_for(ws.receive_text(),10)
            if len(data)>512:
                raise Fault("START_SIZE")
            epoch=speech.begin(data)
            limit=speech.max_seconds()
            rec=await asyncio.to_thread(speech.offline)
            stream=speech.Stream(epoch,rec,max_seconds=limit)
            await ws.send_json(stream.reply("ready"))
            while time.monotonic()-stream.start<limit:
                msg=await asyncio.wait_for(ws.receive(),12)
                if msg["type"]=="websocket.disconnect":
                    return
                if isinstance(msg.get("text"),str):
                    obj=parse(msg["text"])
                    if obj!={"schema":"subactor.duplex/stt-close/v1","epoch":epoch} or type(obj.get("epoch")) is not int:
                        raise Fault("STT_END")
                    answer=await asyncio.to_thread(stream.finish)
                    await ws.send_json(answer)
                    await ws.close(code=1000)
                    return
                answer=await asyncio.to_thread(stream.push,msg.get("bytes") or b"")
                await asyncio.wait_for(ws.send_json(answer),4)
            answer=await asyncio.to_thread(stream.finish)
            await ws.send_json(answer)
            await ws.close(code=1000,reason="SESSION_LIMIT")
        except WebSocketDisconnect:
            pass
        except (Fault,ValueError,TypeError,KeyError,asyncio.TimeoutError):
            if ws.client_state.name=="CONNECTED":
                await ws.close(code=1008)
        except Exception:
            if ws.client_state.name=="CONNECTED":
                await ws.close(code=1011)
        finally:
            speech.LOCK.release()
