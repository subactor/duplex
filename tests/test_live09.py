import contextlib
import json
from pathlib import Path
import httpx
import pytest
import yaml
import jsonschema
from duplex.contract import Fault, encode, digest
from duplex.core import Hub
from studio.archive import Archive
from studio.registry import Registry
from studio.live import Journal, PIN, ZERO, SHAPE, check, profile
from studio.server import app_for


def row(journal, **change):
    data=dict(schema=SHAPE,revision=journal.reg.revision,profile=PIN,
              id="a"*32,seq=1,previous=ZERO,epoch=1,scene="A",
              analysis=dict(code="1280",figures=1,swatch="amber"),
              audio=[620,1130],verified=False,execution_authority=False)
    return dict(data,**change)


def test_atomic_record():
    with contextlib.closing(Hub()) as h:
        j=Journal(Registry(),h)
        d=row(j)
        receipt=j.append(d)
        assert not receipt["duplicate"] and receipt["verified"] is False
        assert j.read()["tip"]==digest(encode(d))==receipt["hash"]
        assert j.append(d)["duplicate"] and j.read()["height"]==1
        with pytest.raises(Fault,match="LIVE_CONFLICT"):
            j.append(row(j,epoch=2))
        with pytest.raises(Fault,match="LIVE_CURSOR"):
            j.append(row(j,id="b"*32,seq=2))
        with pytest.raises(Fault,match="LIVE_CURSOR"):
            j.read(1,ZERO)
        assert j.read(1,receipt["hash"])["events"]==[]
        assert h.depth==0


def test_unknown_and_wrong_fields():
    with contextlib.closing(Hub()) as h:
        j=Journal(Registry(),h)
        for patch in (dict(analysis={"figures":1}),dict(scene="X"),dict(scene="B"),
                      dict(audio=[1130,620]),dict(audio=[620,0]),dict(audio=[620.0,1130]),
                      dict(seq=True),dict(epoch=False),dict(id="bad"),dict(previous="bad"),
                      dict(revision="x"),dict(profile="0"*64),dict(schema="unsupported"),
                      dict(verified=True),dict(execution_authority=0),dict(image="pixels"),
                      dict(kind="voice"),dict(tool_calls=[])):
            with pytest.raises(Fault):
                j.append(row(j,**patch))
        assert not j.read()["events"]


def test_restart():
    with contextlib.closing(Hub()) as h:
        j=Journal(Registry(),h)
        d=row(j)
        j.append(d)
        if not hasattr(h.db,"serialize"):
            pytest.skip("SQLite serialization unavailable")
        image=h.db.serialize()
    with contextlib.closing(Hub()) as h2:
        h2.db.deserialize(image)
        j2=Journal(Registry(),h2)
        assert j2.read()["height"]==1 and j2.append(d)["duplicate"]
        assert h2.depth==0


def test_torn_and_modified_storage():
    for sql in ("DELETE FROM av09","DELETE FROM av09_tip","UPDATE av09 SET seq=3",
                "UPDATE av09 SET tag='tampered'","UPDATE av09 SET body='{}'",
                "UPDATE av09_tip SET tag='other'"):
        with contextlib.closing(Hub()) as h:
            j=Journal(Registry(),h)
            j.append(row(j))
            with h.db:
                h.db.execute(sql)
            with pytest.raises(Fault):
                j.read()
            with pytest.raises(Fault):
                j.append(row(j))


def test_pages():
    with contextlib.closing(Hub()) as h:
        j=Journal(Registry(),h)
        tag=ZERO
        for seq in range(1,67):
            tag=j.append(row(j,id=f"{seq:032x}",seq=seq,previous=tag))["hash"]
        result=j.read()
        assert len(result["events"])==64 and result["height"]==66
        page=j.read(64,result["events"][-1]["hash"])
        assert [x["event"]["seq"] for x in page["events"]]==[65,66] and page["tip"]==tag


async def test_live_contract():
    reg=Registry()
    with contextlib.closing(Hub()) as hub, contextlib.closing(Archive(":memory:")) as arc:
        app=app_for(reg,arc,hub)
        j=Journal(reg,hub)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                    base_url="http://testserver") as c:
            for path in ["live","live.js","pixels.js","live.css","rtc-policy.js"]:
                res=await c.get("/studio/"+path)
                assert res.status_code==200 and "camera=()" in res.headers["permissions-policy"]
            url="/studio/live/record"
            case=row(j)
            assert (await c.post(url,json=case,headers={"origin":"http://other.invalid"})).status_code==403
            assert (await c.post(url,content=b"{}")).status_code==415
            assert (await c.post(url,json=dict(case,scene="X"))).status_code==409
            assert (await c.post(url,json=dict(case,audio=[0,0]))).status_code==422
            await c.post(url,json=case)
            assert (await c.post(url,json=case)).json()["duplicate"]
            assert (await c.post(url,json=dict(case,epoch=3))).status_code==409
            d=(await c.get("/studio/live/events")).json()
            assert d["height"]==1 and d["verified"] is False
            assert (await c.get("/studio/live/events?after=1")).status_code==409
            assert (await c.get("/studio/live/events?after=1&anchor="+d["tip"])).json()["events"]==[]


def test_file_restart(tmp_path):
    p=tmp_path/"av09.db"
    with contextlib.closing(Hub(p)) as h:
        j=Journal(Registry(),h)
        d=row(j)
        assert j.append(d)["storage"]=="sqlite"
    with contextlib.closing(Hub(p)) as h:
        j=Journal(Registry(),h)
        assert j.append(d)["duplicate"] and j.read()["height"]==1


def test_lab_schema():
    root=Path(__file__).resolve().parents[1]
    check_compose(lambda path:(root/path).read_bytes())


def check_compose(load):
    validator=jsonschema.Draft202012Validator(json.loads(load("verification/compose-spec.json")))
    for name in ["compose.yaml","compose.lab.yaml","compose.verify.yaml","compose.tests.yaml"]:
        config=yaml.safe_load(load(name))
        validator.validate(config)
        assert "docker.sock" not in str(config)
        for s in config["services"].values():
            assert not s.get("privileged")
            assert all(p.startswith("127.0.0.1:") for p in s.get("ports",[]))
            assert not any(":5900" in p for p in s.get("ports",[]))


def test_rollback_against_saved_tip():
    with contextlib.closing(Hub()) as h:
        j=Journal(Registry(),h)
        ack=j.append(row(j))
        # Even if the complete journal is rolled back, an independently retained
        # consumer cursor is no longer valid.
        with h.db:
            h.db.execute("DELETE FROM av09")
            h.db.execute("DELETE FROM av09_tip")
        with pytest.raises(Fault,match="LIVE_CURSOR"):
            j.read(1,ack["hash"])


def test_pinned_revision():
    reg=Registry()
    reg.revision="a"*64
    with pytest.raises(Fault,match="LIVE_PROFILE_DRIFT"):
        profile(reg)
