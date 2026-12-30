"""Registry Studio 0.6 — próba w pamięci, uruchamiana przy wydaniu 0.5.0."""
import asyncio
import json
from hashlib import sha256
from math import ceil, log
from pathlib import Path
from jsonschema import Draft202012Validator
from duplex.contract import Document, document, encode, parse, digest
from duplex.models import Review

def require(test):
    if not test:
        raise ValueError("fixture mismatch")

def slice_case(raw):
    doc, proof = document(raw.decode("utf-8"))
    h = doc.header
    rows = sorted((r.id, r.topic, r.state) for r in doc.records
                  if (r.asset, r.revision) == (h.asset, h.revision))
    packet = dict(schema="lab.slice/v1", case=h.case_id, asset=h.asset,
                  rev=h.revision, task=h.question, records=rows,
                  sha256=proof["digest"], execution_authority=False)
    require(packet["sha256"] == sha256(raw).hexdigest())
    if not rows or len(encode(packet).encode()) > 600:
        raise ValueError("NEED_EVIDENCE_OR_SMALLER_SCOPE")
    return doc, packet

def choices(packet):
    options = ["ASK", "UNKNOWN", "CONFLICT"] + [
        r[0] for r in packet["records"] if r[1] == "NATIVE_LINK"]
    require(len(options) == len(set(options)) and len(options) <= 8)
    values = [dict(schema="lab.choice/v1", request=digest(encode(packet)),
                   answer=k, execution_authority=False) for k in options]
    validator = Draft202012Validator({"type": "object", "enum": values})
    texts = [encode(x) for x in values]
    grammar = "root ::= " + " | ".join(json.dumps(s) for s in texts)
    return validator, texts, grammar

def probe(path):
    raw = path.read_bytes()
    doc, pkt = slice_case(raw)
    full, _ = asyncio.run(Review().run(doc, "registry-rules"))
    obj = parse(encode(pkt))
    header = dict(schema="lab.registry-case/v0.1", case_id=obj["case"],
        asset=obj["asset"], revision=obj["rev"], question=obj["task"],
        profile="evidence-review/v1", stream="registry.jsonl",
        execution_authority=obj["execution_authority"])
    rows = [dict(id=i, topic=t, state=s, kind="REPORT", asset=obj["asset"],
                 revision=obj["rev"]) for i, t, s in obj["records"]]
    short = Document.model_validate(dict(header=header, records=rows))
    reduced, _ = asyncio.run(Review().run(short, "registry-rules"))
    require(reduced == full and full["reason"] == "NATIVE_FAILURE")
    require(full["evidence_ids"] == ["E-B"] and not full["execution_authority"])
    extra = dict(rows[1], id="new", state="PASS")
    for rev, why in [(7, "CONTRADICTION"), (6, "NATIVE_FAILURE")]:
        test = Document.model_validate(dict(header=header,
            records=rows+[dict(extra, revision=rev)]))
        result, _ = asyncio.run(Review().run(test, "registry-rules"))
        require(result["reason"] == why)
    val, texts, grammar = choices(pkt)
    require(all(val.is_valid(parse(t)) for t in texts))
    literals = grammar.removeprefix("root ::= ").split(" | ")
    require([json.loads(lit) for lit in literals] == texts)
    good = parse(texts[-1])
    bad = [dict(good, answer="E-A"), dict(good, execution_authority=True),
           dict(good, request="0"*64), dict(good, tool_calls=[])]
    require(all(not val.is_valid(t) for t in bad))
    print(path.name, len(raw), len(doc.records), len(encode(pkt).encode()),
          full["reason"], len(texts), len(bad))
    return pkt, grammar

# Wyłącznie fikcyjne budżety i możliwości. Brak wejścia od modelu.
def simulate(*, role="draft", room=6200, age=0, ttl=800, current=True,
             stable=False, lean=False, speech_ok=True, voice_ok=True,
             quality=True, remote=False, confirmed=(), public=False,
             paid=False, online=False, remote_p95=None, price=None, budget=0):
    if not current or ttl <= 0:
        return "STALE"
    if age < 0 or age > 5 or room < 0:
        return "UNKNOWN"
    if role not in ("stt", "tts", "draft", "ar", "desktop"):
        return "UNKNOWN"
    if role == "desktop":
        return "PREVIEW_ONLY"
    if role == "ar":
        return "CACHE_OR_HIDE"
    if role == "stt" and speech_ok and room >= 1000 and ttl >= 180:
        return "LOCAL_STT"
    if role == "tts" and voice_ok and ttl >= 120:
        return "LOCAL_TTS"
    if role == "draft" and quality:
        if room >= 4500 and ttl >= 650 and (not lean or stable):
            return "LOCAL_FULL"
        if room >= 1500 and ttl >= 240:
            return "LOCAL_LEAN"
    if (remote and public and paid and online and role in confirmed
        and remote_p95 is not None and 0 < remote_p95 <= ttl
        and price is not None and 0 <= price <= budget):
        return "REMOTE_CANDIDATE"
    return {"stt":"REPEAT_OR_TYPE", "tts":"CAPTIONS"}.get(role, "ASK")

fixture = dict(remote=True, confirmed=("draft",), public=True, paid=True,
               online=True, room=500, remote_p95=600, price=3, budget=4)
cases = [
    ({}, "LOCAL_FULL"), (dict(room=2400), "LOCAL_LEAN"),
    (dict(lean=True), "LOCAL_LEAN"), (dict(lean=True,stable=True),"LOCAL_FULL"),
    (dict(quality=False), "ASK"), (dict(room=500), "ASK"),
    (dict(age=6), "UNKNOWN"), (dict(role="stt"), "LOCAL_STT"),
    (dict(role="tts"), "LOCAL_TTS"), (dict(role="ar"), "CACHE_OR_HIDE"),
    (dict(role="desktop"), "PREVIEW_ONLY"), (fixture, "REMOTE_CANDIDATE"),
    (dict(fixture,public=False),"ASK"), (dict(fixture,price=None),"ASK"),
    (dict(fixture,price=5),"ASK"), (dict(fixture,online=False),"ASK"),
    (dict(fixture,ttl=400),"ASK"), (dict(fixture,current=False),"STALE"),
    (dict(fixture,role="tts",voice_ok=False),"CAPTIONS"),
    (dict(fixture,role="stt",speech_ok=False),"REPEAT_OR_TYPE"),
    (dict(fixture,role="stt",speech_ok=False,confirmed=("stt",)),"REMOTE_CANDIDATE"),
    (dict(fixture,role="tts",voice_ok=False,confirmed=("tts",)),"REMOTE_CANDIDATE")]
for inputs, expected in cases:
    require(simulate(**inputs) == expected)
print("simulation", len(cases))
files = sorted(Path("profile/fixtures").glob("*-40000.md"))
require(len(files) == 3)
for path in files:
    packet, grammar = probe(path)
print(encode(packet))
print(grammar)

def event(schema):
    obj = dict(schema="wellmanifest.logs/event/v1", eventId="event:lab06-1",
        stream="lab06", sequence=1, eventType="routing.observation",
        severity="INFO", mode="PLAN", occurredAt="2026-12-30T12:00:00Z",
        correlationId="pl-40000", causationId=None, producer="service:lab06",
        source="studio.probe", code=None, subjectRef="urn:example:lab06",
        outcome="OBSERVED", subjectState="simulated", evidence=[],
        inputHash=digest(encode(packet)), receiptRef=None, previousHash="0"*64,
        rawOutputIncluded=False, secretMaterialIncluded=False)
    obj["eventHash"] = digest(encode(obj))
    validator = Draft202012Validator(schema)
    validator.validate(obj)
    invalid = [item for item in Path("examples/guard.jsonl").read_text().splitlines()
               if not validator.is_valid(parse(item))]
    require(len(invalid) == 3)
    print(encode(obj))

event(parse(Path("duplex/logs-event.schema.v1.json").read_bytes()))
for n in [18, 36, 300, 368, 1022, 3000, 3688]:
    print(n, round(100*(1-0.025**(1/n)), 5))
print([ceil(log(0.025) / log(1-cut)) for cut in (0.01,0.001)])
