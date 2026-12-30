import contextlib
import io
import json
from pathlib import Path
import shutil
import pytest
import httpx
import yaml
import jsonschema
from starlette.testclient import TestClient
from duplex.contract import Fault,encode
from duplex.core import Hub
from studio.archive import Archive
from studio.registry import Registry
from studio.server import app_for
from studio import documents, speech

ROOT=Path(__file__).resolve().parents[1]
ORIGIN="http://127.0.0.1:8045"
START=dict(schema="subactor.duplex/stt-open/v1",rate=16000,consent=True,
           format="s16le-mono",epoch=17)


class MockPL:
    def __init__(self):
        self.n=0

    def AcceptWaveform(self,raw):
        assert len(raw)==6400
        self.n+=1
        return self.n==2

    def PartialResult(self):
        return json.dumps({"partial":"pró"})

    def Result(self):
        return json.dumps({"text":"próba"})

    def FinalResult(self):
        return json.dumps({"text":"koniec"})


def test_audio_validation():
    assert speech.begin(encode(START))==17
    for patch in ({"consent":False},{"epoch":True},{"format":"stereo"},{"tool_calls":[]},
                  {"rate":48000},{"schema":"bad"},{"consent":1}):
        with pytest.raises(Fault):
            speech.begin(encode(dict(START,**patch)))
    a=speech.Stream(17,MockPL())
    with pytest.raises(Fault,match="STT_LENGTH"):
        a.push(b"no")
    frame=(1).to_bytes(4,"big")+bytes(6400)
    assert a.push(frame)["kind"]=="partial"
    with pytest.raises(Fault,match="STT_SEQUENCE"):
        a.push(frame)
    with pytest.raises(Fault,match="STT_SEQUENCE"):
        a.push((3).to_bytes(4,"big")+bytes(6400))
    assert a.push((2).to_bytes(4,"big")+bytes(6400))["kind"]=="segment"
    assert a.finish()["kind"]=="final"
    with pytest.raises(Fault):
        a.finish()


def test_fields():
    t="Faktura nr FV/1\nData: 2026-03-02\nBrutto: 1 280,00 PLN"
    d=documents.fields(t)
    assert d["amount"]["value"]=="1280.00 PLN"
    assert d["id"]["value"]=="FV/1" and d["date"]["value"]=="2026-03-02"
    assert documents.fields(t+"\nBrutto: 17,00 PLN")["amount"]["status"]=="CONFLICT"
    assert documents.fields("Data: 2026-15-35")["date"]["status"]=="UNKNOWN"
    for payload,kind,page in [(b"", "application/pdf",1),(b"foreign","application/pdf",1),
                              (b"foreign","image/png",1),(b"file","image/jpeg",0)]:
        with pytest.raises(documents.DocumentError):
            documents.analyze(payload,kind,page)


def test_media_runtime():
    if not all(shutil.which(k) for k in ("pdftocairo","pdftotext","tesseract")):
        pytest.skip("media binaries not installed")
    pytest.importorskip("PIL")
    from media.fixtures import card
    img=card()
    for fmt,mime in [("PNG","image/png"),("JPEG","image/jpeg"),("PDF","application/pdf")]:
        b=io.BytesIO()
        img.save(b,fmt,resolution=110,quality=95)
        d=documents.analyze(b.getvalue(),mime)
        assert not d["verified"] and not d["execution_authority"]
        assert d["fields"]["amount"]["value"]=="1280.00 PLN"
        assert d["engine"]==("PDF_OCR" if fmt=="PDF" else "OCR")


async def test_media_http(monkeypatch):
    reg=Registry()
    with contextlib.closing(Hub()) as hub, contextlib.closing(Archive(":memory:")) as arc:
        monkeypatch.delenv("DUPLEX_MEDIA",raising=False)
        app=app_for(reg,arc,hub)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url=ORIGIN) as c:
            assert (await c.get("/studio/media")).status_code==404
        monkeypatch.setenv("DUPLEX_MEDIA","1")
        app=app_for(reg,arc,hub)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url=ORIGIN) as c:
            for endpoint in ("media","media.js","quality.js","pcm.js","media.css","live"):
                response=await c.get("/studio/"+endpoint)
                assert response.status_code==200
                value="camera=(self)" if endpoint=="media" else "camera=()"
                assert value in response.headers["permissions-policy"]
                assert "no-store" in response.headers["cache-control"]
            url="/studio/media/analyze"
            h={"content-type":"application/pdf","origin":ORIGIN,"x-duplex-input":"document",
               "x-duplex-consent":"once"}
            assert (await c.post(url,headers=h,content=b"bad")).status_code==422
            for key,val,code in [("origin","http://other.invalid",403),
                                 ("x-duplex-consent","no",403),
                                 ("x-duplex-input","camera",415),
                                 ("content-type","text/plain",415)]:
                assert (await c.post(url,headers={**h,key:val},content=b"x")).status_code==code
            monkeypatch.setattr(documents,"MAX_FILE",10)
            assert (await c.post(url,headers=h,content=b"12345678901")).status_code==413
            monkeypatch.setattr(documents,"MAX_FILE",6*1024*1024)
            from starlette.requests import ClientDisconnect
            from studio import media as media_mod
            async def disconnect(_req,_limit):
                raise ClientDisconnect()
            orig_upload=media_mod.upload
            monkeypatch.setattr(media_mod,"upload",disconnect)
            res=await c.post(url,headers=h,content=b"x")
            assert res.status_code==400
            body=res.json()
            assert body["code"]=="CLIENT_DISCONNECTED" and body["verified"] is False and body["execution_authority"] is False
            monkeypatch.setattr(media_mod,"upload",orig_upload)
            assert (await c.post(url,headers=h,content=b"bad")).status_code==422
            assert (await c.get("/")).headers["referrer-policy"]=="no-referrer"
            assert (await c.get("/studio/live")).headers["referrer-policy"]=="no-referrer"
            assert hub.depth==0 and arc.recent(reg)==[]
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://127.0.0.1:18945") as c_alt:
            csp=(await c_alt.get("/studio/media")).headers["content-security-policy"]
            assert "connect-src 'self' ws://127.0.0.1:18945 ws://localhost:18945" in csp
            assert "8045" not in csp


def test_speech_ws(monkeypatch):
    from starlette.websockets import WebSocketDisconnect
    monkeypatch.setenv("DUPLEX_MEDIA","1")
    monkeypatch.setattr(speech,"offline",MockPL)
    with contextlib.closing(Hub()) as hub, contextlib.closing(Archive(":memory:")) as arc:
        # Use the in-process ASGI transport only, without Studio lifespan services.
        client=TestClient(app_for(Registry(),arc,hub))
        path="ws://127.0.0.1:8045/studio/media/speech"
        def connect(origin=ORIGIN):
            return client.websocket_connect(path,headers={"origin":origin},subprotocols=["duplex.audio.v1"])
        with pytest.raises(WebSocketDisconnect):
            with connect("http://other.invalid"):
                pass
        with connect() as ws:
            ws.send_json(START)
            assert ws.receive_json()["kind"]=="ready"
            for seq,kind in [(1,"partial"),(2,"segment")]:
                ws.send_bytes(seq.to_bytes(4,"big")+bytes(6400))
                reply=ws.receive_json()
                assert reply["seq"]==seq and reply["kind"]==kind
                assert not reply["execution_authority"] and not reply["verified"]
            ws.send_json({"schema":"subactor.duplex/stt-close/v1","epoch":17})
            assert ws.receive_json()["kind"]=="final"
        with speech.LOCK:
            with connect() as ws:
                with pytest.raises(WebSocketDisconnect) as exc:
                    ws.receive_json()
                assert exc.value.code==1013
        with connect() as ws:
            ws.send_json(START)
            assert ws.receive_json()["kind"]=="ready"
            ws.send_bytes((2).to_bytes(4,"big")+bytes(6400))
            with pytest.raises(WebSocketDisconnect):
                ws.receive_json()
        assert hub.depth==0


def test_compose_profile():
    check_profile(lambda p:(ROOT/p).read_bytes())


def check_profile(read):
    from media.model import CATALOG_SHA256
    cfg=yaml.safe_load(read("compose.media.yaml"))
    jsonschema.Draft202012Validator(json.loads(read("verification/compose-spec.json"))).validate(cfg)
    assert cfg["services"]["studio"]["build"]["dockerfile"]=="Dockerfile.media"
    assert cfg["services"]["studio"]["build"]["args"]["DUPLEX_VOSK_SHA256"]==f"${{DUPLEX_VOSK_SHA256:-{CATALOG_SHA256}}}"
    assert all(not x.get("devices") and not x.get("privileged") for x in cfg["services"].values())
