"""A single, pinned, synthetic RTC profile. No media capture, model or tool dispatch."""
from importlib.resources import files

from fastapi import Request

from duplex import ledger
from duplex.api import read
from duplex.contract import Fault, digest, document, encode, wire
from duplex.models import Review

PIN = "d16e04cd1decc5de93492f7394c01f97ad6f23c8e23234d96f61eced452486fe"


def fixture(reg):
    reg.verify()
    raw = files("studio").joinpath("pl-40000.md").read_bytes()
    text = raw.decode("utf-8")
    if len(raw) != 40000 or digest(text) != PIN:
        raise Fault("SOURCE_DRIFT")
    doc, proof = document(text)
    h = doc.header
    rows = sorted([x.id, x.topic, x.state] for x in doc.records
                  if (x.asset, x.revision) == (h.asset, h.revision))
    packet = dict(schema="lab.slice/v1", case=h.case_id, asset=h.asset, rev=h.revision,
                  task=h.question, records=rows, sha256=proof["digest"], execution_authority=False)
    if not rows or len(encode(packet).encode()) > 600:
        raise Fault("SLICE_BUDGET")
    frame = dict(version="registry.duplex/1", project="oqlos/dsllm", registry_id="lab:rtc",
                 registry_revision=reg.revision, conversation_id="rtc-"+reg.revision,
                 message_id="pl-40000-v1", actor_id="synthetic", kind="ask",
                 model="registry-rules", document=text)
    envelope = dict(schema="subactor.duplex/rtc-sample/v1", slice=packet,
                    conversation_id=frame["conversation_id"], registry_revision=reg.revision,
                    message_id=frame["message_id"], registry_id=frame["registry_id"],
                    turn=1, execution_authority=False)
    return envelope, frame, doc


def validate(envelope, expected):
    # Compare canonical forms, including scalar types. False and 0 must differ.
    if len(encode(envelope).encode()) > 1024 or encode(envelope) != encode(expected):
        raise Fault("RTC_BINDING")


def record(reg, hub, data):
    expected, frame, _ = fixture(reg)
    validate(data, expected)
    # This profile is intentionally restricted to one question per Registry version.
    # Check storage integrity before acknowledging a replay.
    ledger.verify(hub.db)
    cid = frame["conversation_id"]
    if hub.height(cid) > 2 or (hub.height(cid) and not hub.get(cid, frame["message_id"])):
        raise Fault("REGISTRY_CONFLICT")
    ack = hub.submit(frame)
    return dict(ack, execution_authority=False, verified=False,
                request=digest(encode(expected)))


async def state(reg, hub):
    expected, frame, doc = fixture(reg)
    cid, mid = frame["conversation_id"], frame["message_id"]
    ledger.verify(hub.db)
    history = hub.history(cid, 0, 3)
    result = dict(schema="subactor.duplex/rtc-state/v1", conversation_id=cid,
                  registry_revision=reg.revision, message_id=mid, request=digest(encode(expected)),
                  stage="ABSENT", cursor=0, verified=False, execution_authority=False)
    if not history:
        return result
    first = history[0]
    if (len(history) > 2 or first["type"] != "input" or first["message_id"] != mid
            or first.get("source", {}).get("digest") != PIN
            or encode(first["document"]) != encode(wire(doc))
            or any(first.get(k) != v for k, v in frame.items() if k != "document")):
        raise Fault("RTC_BINDING")
    result.update(stage="UNKNOWN", cursor=1, tip=first["event_hash"])
    if len(history) == 1:
        return result
    reply = history[1]
    if (reply["reply_to"] != mid or reply["source_digest"] != PIN
            or reply["registry_revision"] != reg.revision or reply["verified"] is not False):
        raise Fault("RTC_BINDING")
    result.update(cursor=2, tip=reply["event_hash"])
    if reply["type"] == "error":
        return dict(result, error=reply["code"])
    advice, _ = await Review().run(doc, "registry-rules")
    if reply["type"] != "advice" or encode(reply.get("document")) != encode(advice):
        raise Fault("RTC_BINDING")
    return dict(result, stage="ADVICE", document=advice)


def install(app, reg, hub):
    @app.get("/studio/rtc/sample")
    async def sample():
        return fixture(reg)[0]

    @app.post("/studio/rtc/record")
    async def save(request: Request):
        return record(reg, hub, await read(request))

    @app.get("/studio/rtc/state")
    async def resume():
        return await state(reg, hub)
