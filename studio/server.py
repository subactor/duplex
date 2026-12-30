"""One local UI/API with an in-process read-only graph compiler. No external connectors."""

import os
from importlib.resources import files

from fastapi import Request
from fastapi.responses import JSONResponse, Response

from duplex.api import create, read
from duplex.contract import Fault
from duplex.origin import OriginPolicy

from .flow import Brief, Build, Intent, compare, interpret, preview, propose


def app_for(reg, archive, hub, origin_policy=None):
    policy = origin_policy or OriginPolicy.from_env()
    app = create(hub, origin_policy=policy)
    media = os.environ.get("DUPLEX_MEDIA")=="1"

    @app.middleware("http")
    async def harden(request, call_next):
        if request.url.path.startswith("/studio/") and request.method == "POST" and not (media and request.url.path == "/studio/media/analyze"):
            if request.headers.get("content-type", "").split(";")[0] != "application/json":
                return JSONResponse({"code": "JSON_REQUIRED"}, 415)
        resp = await call_next(request)
        if request.url.path == "/" or request.url.path.startswith("/studio/"):
            resp.headers["Permissions-Policy"] = "camera=(), microphone=(), display-capture=(), geolocation=()"
            resp.headers["Referrer-Policy"] = "no-referrer"
            if media and request.url.path == "/studio/media":
                resp.headers["Permissions-Policy"] = "camera=(self), microphone=(self), display-capture=(), geolocation=()"
            resp.headers["Cache-Control"] = "no-store"
            resp.headers["X-Content-Type-Options"] = "nosniff"
            resp.headers["Content-Security-Policy"] = (
                "default-src 'self'; connect-src 'self'; form-action 'none'; script-src 'self'; style-src 'self'; base-uri 'none'; frame-ancestors 'none'; object-src 'none'"
            )
            if media and request.url.path=="/studio/media":
                client_host = request.client.host if request.client else None
                ws_origins = policy.ws_connect_sources(request.headers, request.url.scheme, client_host)
                connect_src = f"connect-src 'self' {ws_origins}" if ws_origins else "connect-src 'self'"
                resp.headers["Content-Security-Policy"] = (
                    resp.headers["Content-Security-Policy"].replace("connect-src 'self'", connect_src)
                    + "; media-src 'self' blob:; worker-src 'self'"
                )
        return resp

    def static(name, mime):
        return Response(files("studio").joinpath("ui").joinpath(name).read_bytes(), media_type=mime)

    @app.get("/")
    async def home():
        page=static("index.html", "text/html")
        if media:
            return Response(page.body.replace(b'<div class="mode">', b'<div class="mode"><a href="/studio/media">Dokument, kamera i mowa</a> &nbsp; '),media_type="text/html")
        return page

    @app.get("/studio/app.js")
    async def script():
        return static("app.js", "application/javascript")

    @app.get("/studio/style.css")
    async def style():
        return static("style.css", "text/css")

    @app.get("/favicon.ico", include_in_schema=False)
    @app.get("/studio/icon.svg", include_in_schema=False)
    async def icon():
        return static("icon.svg", "image/svg+xml")

    @app.get("/studio/index")
    async def index():
        return dict(reg.index(), history=archive.recent(reg))

    @app.get("/studio/graphs/{name}")
    async def graph(name: str):
        reg.verify()
        if name not in reg.graphs:
            raise Fault("UNKNOWN_FLOW")
        return reg.graphs[name]

    @app.post("/studio/voice")
    async def voice(request: Request):
        return interpret(reg, Intent.model_validate(await read(request)))

    @app.post("/studio/decision")
    async def decision(request: Request):
        return propose(reg, Brief.model_validate(await read(request)))

    @app.post("/studio/compare")
    async def compare_answer(request: Request):
        raw = await read(request)
        if set(raw) != {"brief", "answer"}:
            raise Fault("ANSWER_FIELDS")
        return compare(reg, Brief.model_validate(raw["brief"]), raw["answer"])

    @app.post("/studio/writers/{node}/request")
    async def writer_request(node: str, request: Request):
        from .ports import completion

        return completion(reg, Build.model_validate(await read(request)), node)

    @app.post("/studio/writers/{node}/decode")
    async def writer_answer(node: str, request: Request):
        from .ports import decode

        raw = await read(request)
        if set(raw) != {"preview", "completion"}:
            raise Fault("WRITER_FIELDS")
        return decode(reg, Build.model_validate(raw["preview"]), node, raw["completion"])

    @app.post("/studio/preview")
    async def draft(request: Request):
        return preview(reg, Build.model_validate(await read(request)))

    @app.post("/studio/archive")
    async def store(request: Request):
        return archive.save(reg, Build.model_validate(await read(request)))

    @app.get("/studio/archive/{urn}")
    async def resolve(urn: str):
        return archive.read(reg, urn)

    from .rtc import install
    install(app, reg, hub)

    @app.get("/studio/rtc")
    async def rtc_page():
        return static("rtc.html", "text/html")

    @app.get("/studio/rtc.js")
    async def rtc_script():
        return static("rtc.js", "application/javascript")

    @app.get("/studio/rtc-policy.js")
    async def rtc_policy():
        return static("rtc-policy.js", "application/javascript")

    @app.get("/studio/rtc.css")
    async def rtc_css():
        return static("rtc.css", "text/css")

    from .live import install as install_live
    install_live(app, reg, hub, static)
    if media:
        from .media import install as install_media
        install_media(app, static, policy=policy)
    return app
