"""Synthetic only. No listener, broker, microphone, model or external endpoint."""
import asyncio
import contextlib
import json
from pathlib import Path

import httpx
import pytest

from duplex.contract import Fault, digest, encode, parse
from duplex.core import Hub
from studio.archive import Archive
from studio.registry import Registry
from studio.rtc import fixture, record, state
from studio.server import app_for


def test_false_not_numeric_or_implicit():
    reg = Registry()
    current, frame, doc = fixture(reg)
    with contextlib.closing(Hub()) as hub:
        assert len(frame["document"].encode()) == 40000
        assert len(encode(current["slice"]).encode()) == 269
        assert current["slice"]["records"] == [
            ["E-A", "ADAPTER_TEST", "PASS"], ["E-B", "NATIVE_LINK", "FAIL"]
        ]
        for change in ({"turn": True}, {"registry_revision":"old"}, {"execution_authority":0},
                       {"execution_authority":True}, {"message_id":"other"},
                       {"kind":"voice"}, {"schema":"unknown"}, {"turn":2},
                       {"slice":dict(current["slice"], sha256="0"*64)},
                       {"slice":dict(current["slice"], records=[])},
                       {"tool_calls":[]}, {"comment":"x"*1500}):
            with pytest.raises(Fault, match="RTC_BINDING"):
                record(reg, hub, dict(current, **change))
        assert hub.depth == 0


async def test_unfinished_and_drift():
    reg = Registry()
    current, _, _ = fixture(reg)
    cid = current["conversation_id"]
    with contextlib.closing(Hub()) as hub:
        assert (await state(reg,hub))["stage"] == "ABSENT"
        record(reg,hub,current)
        assert hub.depth == 1
        assert (await state(reg,hub))["stage"] == "UNKNOWN"
        assert record(reg,hub,current)["duplicate"]
        assert hub.height(cid) == 1
        with hub.db:
            hub.db.execute("UPDATE event SET body='{}'")
        with pytest.raises(Fault, match="HISTORY_DRIFT"):
            record(reg,hub,current)


async def test_ack_loss_replay():
    reg = Registry()
    with contextlib.closing(Hub()) as hub, contextlib.closing(Archive(":memory:")) as arc:
        app = app_for(reg,arc,hub)
        async with hub.running(), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),base_url="http://testserver") as c:
            for path in ["rtc","rtc.js","rtc-policy.js","rtc.css"]:
                res=await c.get("/studio/"+path)
                assert res.status_code==200 and "script-src 'self'" in res.headers["content-security-policy"]
            p=(await c.get("/studio/rtc/sample")).json()
            url="/studio/rtc/record"
            assert (await c.post(url, json=dict(p,kind="voice"))).status_code==409
            assert (await c.post(url, content=b"{}")).status_code==415
            assert (await c.post(url, content=b'{"a":0,"a":0}', headers={
                "content-type":"application/json"})).json()["code"]=="DUPLICATE_KEY"
            assert (await c.post(url, json=p, headers={"origin":"http://other.invalid"})).status_code==403
            assert hub.depth==0
            cid=p["conversation_id"]
            mid=p["message_id"]
            await c.post(url,json=p)  # drop the ACK before it reaches the caller
            answer=await hub.wait(cid,mid,2)
            result=(await c.get("/studio/rtc/state")).json()
            assert result["stage"]=="ADVICE" and result["cursor"]==2
            assert result["document"]["reason"]=="NATIVE_FAILURE"
            assert result["tip"]==answer["event_hash"]
            assert not result["execution_authority"] and not result["verified"]
            ack=(await c.post(url,json=p)).json()
            assert ack["duplicate"] and ack["stage"]=="RECORDED" and ack["storage"]=="memory"
            assert ack["request"]==result["request"]==digest(encode(p))
            assert hub.height(cid)==2
            for event in hub.history(cid):
                entry={"consumer_id":"offline-08","conversation_id":cid,
                       "seq":event["seq"],"event_hash":event["event_hash"]}
                assert not hub.checkpoint(entry)["duplicate"]
                assert hub.checkpoint(entry)["duplicate"]
            assert hub.cursor("offline-08",cid)["after"]==2


async def test_restart_sqlite(tmp_path):
    reg = Registry()
    current,_,_=fixture(reg)
    p=tmp_path/"rtc.db"
    with contextlib.closing(Hub(p)) as h:
        async with h.running():
            assert record(reg,h,current)["storage"]=="sqlite"
            await h.wait(current["conversation_id"],current["message_id"],2)
            before=await state(reg,h)
    with contextlib.closing(Hub(p)) as h:
        assert await state(reg,h)==before
        assert record(reg,h,current)["duplicate"]
        assert h.depth==0

async def test_serialized_restart_without_files():
    reg=Registry()
    current,_,_=fixture(reg)
    with contextlib.closing(Hub()) as hub:
        if not hasattr(hub.db, "serialize"):
            pytest.skip("SQLite serialization unavailable")
        async with hub.running():
            record(reg,hub,current)
            await hub.wait(current["conversation_id"], current["message_id"],2)
            before=await state(reg,hub)
        image=hub.db.serialize()
    with contextlib.closing(Hub()) as recovered:
        recovered.db.deserialize(image)
        assert before==await state(reg,recovered)
        assert record(reg,recovered,current)["duplicate"]
        assert recovered.depth==0


async def test_incomplete_result_after_restart():
    from duplex.models import Review

    computed=asyncio.Event()

    class Pause(Review):
        async def run(self,*args):
            await super().run(*args)
            computed.set()
            await asyncio.Event().wait()

    reg=Registry()
    current,_,_=fixture(reg)
    with contextlib.closing(Hub(review=Pause())) as hub:
        if not hasattr(hub.db,"serialize"):
            pytest.skip("SQLite serialization unavailable")
        async with hub.running():
            record(reg,hub,current)
            await asyncio.wait_for(computed.wait(),2)
        image=hub.db.serialize()
    with contextlib.closing(Hub()) as recovered:
        recovered.db.deserialize(image)
        async with recovered.running():
            event=await recovered.wait(current["conversation_id"],current["message_id"],2)
            assert event["code"]=="INTERRUPTED_OUTCOME_UNKNOWN"
            result=await state(reg,recovered)
            assert result["stage"]=="UNKNOWN" and not result["verified"]
            assert "document" not in result and recovered.depth==0


def test_repeated_receipt_checks_body():
    reg=Registry()
    _,frame,_=fixture(reg)
    with contextlib.closing(Hub()) as hub:
        hub.submit(frame)
        with hub.db:
            hub.db.execute("UPDATE event SET body='{}'")
        with pytest.raises(Fault,match="HISTORY_DRIFT"):
            hub.submit(frame)


def test_capacity_and_id_conflict():
    reg=Registry()
    current,frame,_=fixture(reg)
    with contextlib.closing(Hub(capacity=1)) as hub:
        record(reg,hub,current)
        with pytest.raises(Fault,match="ID_CONFLICT"):
            hub.submit(dict(frame,actor_id="someone-else"))
        with pytest.raises(Fault,match="QUEUE_FULL"):
            hub.submit(dict(frame,message_id="other"))
        assert hub.depth==1
