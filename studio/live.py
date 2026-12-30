"""Local synthetic media journal. Persistence only on an explicit record request."""
import re
from importlib.resources import files

from fastapi import Request
from duplex.api import read
from duplex.contract import Fault, digest, encode, parse

PIN = "87bfe88d8e4ac463c3e94c60e7d3dc3ddb33f98b7daef6e5fa7ba2c01b12fa36"
REGISTRY_PIN = "d9807e840ed9372aaad093cb8ad7b9e2ee12542f416b2161d62c25e1fac466ea"
ZERO = "0"*64
CAPACITY = 4096
MAX_EPOCH = 2**31 - 1
SHAPE = "subactor.duplex/av-observation/v1"
KEYS = {"schema","revision","profile","seq","previous","id","epoch","scene","analysis",
        "audio","verified","execution_authority"}


def profile(reg):
    reg.verify()
    if reg.revision!=REGISTRY_PIN:
        raise Fault("LIVE_PROFILE_DRIFT")
    text = files("studio").joinpath("live-profile.json").read_bytes().decode("utf8")
    if digest(text) != PIN:
        raise Fault("LIVE_PROFILE_DRIFT")
    return parse(text)


def identity(reg):
    return digest(encode([reg.revision, PIN, SHAPE]))


def check(reg, data, p):
    if (type(data) is not dict or set(data)!=KEYS or data["schema"]!=SHAPE
        or data["execution_authority"] is not False or data["verified"] is not False
        or type(data["seq"]) is not int or not 1<=data["seq"]<=CAPACITY
        or type(data["epoch"]) is not int or not 1<=data["epoch"]<=MAX_EPOCH
        or not isinstance(data["id"],str) or not re.fullmatch("[a-f0-9]{32}",data["id"])
        or not isinstance(data["previous"],str) or not re.fullmatch("[a-f0-9]{64}",data["previous"])
        or data["revision"]!=reg.revision or data["profile"]!=PIN
        or data["scene"] not in ("A","B") or len(encode(data).encode())>1024):
        raise Fault("LIVE_BINDING")
    if (encode(data["analysis"])!=encode(p["scenes"][data["scene"]])
        or encode(data["audio"])!=encode([p["tone_a_hz"],p["tone_b_hz"]])):
        raise Fault("LIVE_UNCONFIRMED")


class Journal:
    """One local synthetic stream per registry revision, sharing the Studio SQLite owner."""
    def __init__(self,reg,hub):
        self.reg=reg
        self.db=hub.db
        self.storage="memory" if hub.path==":memory:" else "sqlite"
        self.key=identity(reg)
        with self.db:
            self.db.execute("""CREATE TABLE IF NOT EXISTS av09 (
                stream TEXT, seq INTEGER, mid TEXT, body TEXT NOT NULL, tag TEXT NOT NULL,
                PRIMARY KEY(stream,seq), UNIQUE(stream,mid))""")
            self.db.execute("""CREATE TABLE IF NOT EXISTS av09_tip (
                stream TEXT PRIMARY KEY, seq INTEGER NOT NULL, tag TEXT NOT NULL)""")
        self.read()

    def scan(self,p):
        seq,tip=0,ZERO
        result=[]
        for n,mid,body,tag in self.db.execute(
            "SELECT seq,mid,body,tag FROM av09 WHERE stream=? ORDER BY seq",(self.key,)):
            row=parse(body)
            check(self.reg,row,p)
            if (n!=seq+1 or row["seq"]!=n or mid!=row["id"] or row["previous"]!=tip
                or encode(row)!=body or digest(body)!=tag):
                raise Fault("LIVE_DRIFT")
            seq,tip=n,tag
            result.append({"event":row,"hash":tag})
        end=self.db.execute("SELECT seq,tag FROM av09_tip WHERE stream=?",(self.key,)).fetchone()
        if (end or (0,ZERO))!=(seq,tip):
            raise Fault("LIVE_DRIFT")
        return result

    def read(self,after=0,anchor=ZERO):
        p=profile(self.reg)
        rows=self.scan(p)
        if not 0<=after<=len(rows) or (rows[after-1]["hash"] if after else ZERO)!=anchor:
            raise Fault("LIVE_CURSOR")
        return dict(schema="subactor.duplex/av-log/v1",stream=self.key,revision=self.reg.revision,
                    profile=PIN,storage=self.storage,height=len(rows),limit=CAPACITY,
                    tip=rows[-1]["hash"] if rows else ZERO,events=rows[after:after+64],
                    execution_authority=False,verified=False)

    def append(self,data):
        p=profile(self.reg)
        check(self.reg,data,p)
        body=encode(data)
        tag=digest(body)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            rows=self.scan(p)
            prior=next((x for x in rows if x["event"]["id"]==data["id"]),None)
            if prior:
                if prior["hash"]!=tag:
                    raise Fault("LIVE_CONFLICT")
            else:
                if len(rows)>=CAPACITY:
                    raise Fault("LIVE_FULL")
                if (data["seq"]!=len(rows)+1 or data["previous"]!=(rows[-1]["hash"] if rows else ZERO)):
                    raise Fault("LIVE_CURSOR")
                self.db.execute("INSERT INTO av09 VALUES (?,?,?,?,?)",
                                (self.key,data["seq"],data["id"],body,tag))
                self.db.execute("INSERT OR REPLACE INTO av09_tip VALUES (?,?,?)",
                                (self.key,data["seq"],tag))
        return dict(schema="subactor.duplex/av-receipt/v1",stage="RECORDED",storage=self.storage,
                    id=data["id"],seq=data["seq"],hash=tag,duplicate=bool(prior),
                    verified=False,execution_authority=False)


def install(app,reg,hub,static):
    # Custom flow profiles may still use the regular Studio endpoints.
    journal=Journal(reg,hub) if reg.revision==REGISTRY_PIN else None

    @app.get("/studio/live")
    async def live_page():
        return static("live.html","text/html")

    @app.get("/studio/live.js")
    async def live_js():
        return static("live.js","application/javascript")

    @app.get("/studio/pixels.js")
    async def pixels():
        return static("pixels.js","application/javascript")

    @app.get("/studio/live.css")
    async def live_css():
        return static("live.css","text/css")

    @app.get("/studio/live/events")
    async def events(after:int=0,anchor:str=ZERO):
        if journal is None:
            raise Fault("LIVE_PROFILE_DRIFT")
        return journal.read(after,anchor)

    @app.post("/studio/live/record")
    async def record(request:Request):
        if journal is None:
            raise Fault("LIVE_PROFILE_DRIFT")
        return journal.append(await read(request))
