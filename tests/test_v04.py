import asyncio
import contextlib
import json
import xml.etree.ElementTree as ET

import httpx
import pytest
import rfc8785
from test_protocol import lab
from test_registry import catalog, sha

from duplex import d1, follower
from duplex.api import create
from duplex.artifacts import Vault, build
from duplex.contract import Fault, Frame, digest, document, encode, wire
from duplex.core import Hub
from duplex.native_journal import verify_chain
from duplex.native_registry_loader import verify_projection_strict
from duplex.proof import anchor, require_anchor
from duplex.registry import Catalog


def candidate(frame):
    d = wire(document(Frame.model_validate(frame).document)[0])
    x = d["records"][0]
    d["records"] = [
        dict(x, id="AA", topic="BINDING", description="untrusted prose"),
        dict(x, id="BB", topic="REVIEW"),
    ]
    return dict(frame, document=d)


def response(p):
    return {
        "schema": "lab.d1-answer/v1",
        "model": "d1:2b",
        "request_sha256": p["request_sha256"],
        "choice": "E01",
        "probabilities": {
            "E01": 0.8,
            "E02": 0.14,
            "NO_MATCH": 0.02,
            "CLARIFY": 0.02,
            "DEFER_TO_OWNER": 0.02,
        },
        "confidence": 0.8,
    }


def test_reuse_advisors():
    doctor = d1.agent_state(
        "doctor", {"status": "blocked", "error": "DO NOT COPY", "summary": {"high": 2}}
    )
    guard = d1.agent_state(
        "guard",
        {"policyId": "sample", "observations": [{"kind": "stale", "description": "DO NOT COPY"}]},
    )
    assert "DO NOT COPY" not in encode([doctor, guard])
    assert doctor["option_count"] == 2 and guard["state"]["counts"]["observations"] == 1
    assert doctor["model_ref"] == "d1:2b" and guard["model_ref"] == "d1:3b"
    assert not (guard["execution_authority"] or doctor["execution_authority"])
    assert "proc://" not in encode([doctor, guard])
    with pytest.raises(Fault):
        d1.agent_state("guard", {"tickets": [{}] * 257})


def test_d1_native_advisory(frame):
    with contextlib.closing(Hub()) as h:
        h.submit(candidate(frame))
        p = d1.packet(h, "c-01", "m1")
        assert "untrusted prose" not in encode(p) and "remediation" not in encode(p)
        assert set(p["questions"]["review"]["criteria"]) == set(response(p)["probabilities"])
        a = d1.observe(h, "c-01", "m1", response(p))
        assert (
            a["candidate_id"] == "AA"
            and a["classification"] == "REVIEW_ONLY"
            and not a["verified"]
            and not a["execution_authority"]
        )
        assert d1.observe(h, "c-01", "m1")["classification"] == "UNKNOWN" and h.height("c-01") == 1
        h.submit(dict(frame, message_id="m2"))
        with pytest.raises(Fault, match="D1_NOT_ELIGIBLE"):
            d1.packet(h, "c-01", "m2")


@pytest.mark.parametrize(
    "flaw",
    [
        "stale",
        "model",
        "extra",
        "missing",
        "negative",
        "sum",
        "low",
        "nan",
        "wrong",
        "grant",
        "bool",
    ],
)
def test_d1_refuse(frame, flaw):
    with contextlib.closing(Hub()) as h:
        h.submit(candidate(frame))
        a = response(d1.packet(h, "c-01", "m1"))
        dist = a["probabilities"]
        if flaw == "stale":
            a["request_sha256"] = "a" * 64
        if flaw == "model":
            a["model"] = "d1:3b"
        if flaw == "extra":
            dist["OTHER"] = 0
        if flaw == "missing":
            del dist["E02"]
        if flaw == "negative":
            dist["E02"] = -0.14
        if flaw == "sum":
            dist["E02"] = 0.141
        if flaw == "low":
            a["confidence"] = 0.6
        if flaw == "nan":
            dist["E02"] = float("nan")
        if flaw == "wrong":
            a["choice"] = "E02"
        if flaw == "grant":
            a["execution_authority"] = True
        if flaw == "bool":
            dist["E02"] = True
        with pytest.raises(ValueError):
            d1.observe(h, "c-01", "m1", a)


@pytest.mark.parametrize("choice", ["NO_MATCH", "CLARIFY", "DEFER_TO_OWNER", "tie"])
def test_d1_abstain(frame, choice):
    with contextlib.closing(Hub()) as h:
        h.submit(candidate(frame))
        a = response(d1.packet(h, "c-01", "m1"))
        dist = a["probabilities"]
        if choice == "tie":
            dist["E01"] = dist["E02"] = a["confidence"] = 0.47
        else:
            dist[choice], dist["E01"] = dist["E01"], dist[choice]
            a["choice"] = choice
        out = d1.observe(h, "c-01", "m1", a)
        assert out["candidate_id"] is None and out["reason"] == "ABSTAIN"


def strict_fixture(root):
    p, m, s = catalog(root)
    extra = root / "view.schema.json"
    extra.write_bytes(b'{"read_only":true}')
    data = json.loads(p.read_bytes())
    data["source_dsl"] = s.name
    p.write_text(encode(data))
    meta = json.loads(m.read_bytes())
    meta.update(
        artifactSha256=sha(p.read_bytes()),
        semanticSha256=sha(rfc8785.dumps(data)),
        extraArtifacts=[dict(path=extra.name, artifactSha256=sha(extra.read_bytes()))],
    )
    m = p.with_name(p.name + ".meta.json")
    m.write_text(encode(meta))
    return p, m, s, extra


async def test_strict_loader_and_drift(tmp_path, frame):
    p, m, s, x = strict_fixture(tmp_path)
    assert verify_projection_strict(p, tmp_path)["projection"]["entry_count"] == 2
    with pytest.raises(Fault, match="CATALOG_ROOT_REQUIRED"):
        Catalog(p, m, s)
    pin = Catalog(p, m, s, root=tmp_path).pin
    cat = Catalog(p, m, s, root=tmp_path, expected_pin=pin)
    with contextlib.closing(Hub(catalog=cat)) as h:
        async with h.running():
            h.submit(dict(frame, registry_id=cat.id, registry_revision=cat.revision))
            await h.wait("c-01", "m1")
        view, _ = build(h, "c-01", 2)
        assert view["executionAuthority"] is False
        x.write_bytes(b"{}")
        assert cat.status() == "EXTRA_DRIFT"
        with pytest.raises(Fault, match="EXTRA_DRIFT"):
            build(h, "c-01", 2)
        with pytest.raises(Fault, match="EXTRA_DRIFT"):
            Catalog(p, m, s, root=tmp_path)


@pytest.mark.parametrize(
    "flaw", ["duplicate", "escape", "absolute", "mapping", "symlink", "semantic"]
)
def test_bad_projection(tmp_path, flaw):
    p, m, s, x = strict_fixture(tmp_path)
    meta = json.loads(m.read_bytes())
    rows = meta["extraArtifacts"]
    if flaw == "duplicate":
        rows.extend(rows[:])
    if flaw == "escape":
        rows[0]["path"] = "../elsewhere"
    if flaw == "absolute":
        rows[0]["path"] = str(x)
    if flaw == "mapping":
        meta["extraArtifacts"] = {}
    if flaw == "semantic":
        meta["semanticSha256"] = "sha256:" + "0" * 64
    if flaw == "symlink":
        q = tmp_path / "alternate"
        try:
            q.symlink_to(x)
        except OSError:
            pytest.skip("link not supported")
        rows[0]["path"] = q.name
    m.write_text(encode(meta))
    with pytest.raises(Fault):
        Catalog(p, m, s, root=tmp_path)


async def test_old_valid_copy_and_cursor(frame, tmp_path):
    with contextlib.closing(Hub()) as h:
        async with h.running():
            h.submit(frame)
            await h.wait("c-01", "m1")
        old = anchor(h)
        p = old["tips"][0]
        h.checkpoint(
            dict(
                consumer_id="reader",
                seq=1,
                conversation_id="c-01",
                event_hash=h.history("c-01")[0]["event_hash"],
            )
        )
        snap = anchor(h)
        assert require_anchor(h, old, digest(encode(old))) == "PREFIX_MATCH"
        assert p["seq"] == 2
        with pytest.raises(Fault, match="ANCHOR_PIN"):
            require_anchor(h, snap, "0" * 64)
        with h.db:
            h.db.execute("DELETE FROM cursors")
        with pytest.raises(Fault, match="CURSOR_ROLLBACK"):
            require_anchor(h, snap, digest(encode(snap)))
        with contextlib.closing(Hub()) as other:
            with pytest.raises(Fault, match="HISTORY_ROLLBACK"):
                require_anchor(other, old, digest(encode(old)))


async def test_vault_reopens(frame, tmp_path):
    db = tmp_path / "history.sqlite3"
    path = tmp_path / "views.sqlite3"
    with contextlib.closing(Hub(db)) as h, contextlib.closing(Vault(path)) as v:
        async with h.running():
            h.submit(frame)
            await h.wait("c-01", "m1")
        m = v.save(h, "c-01", 2)
        u = m["urn"]
        assert m == v.save(h, "c-01", 2) and verify_chain(m["journal"])
        assert v.db.execute("SELECT COUNT(*) FROM blobs").fetchone()[0] == 3
        with pytest.raises(Fault, match="RESULT_REQUIRED"):
            v.save(h, "c-01", 1)
    with contextlib.closing(Hub(db)) as h, contextlib.closing(Vault(path)) as v:
        assert json.loads(v.resolve(h, u)[1]) == m
        refs = m["views"][u]["representations"]
        assert ET.fromstring(v.resolve(h, refs["svg"])[1]).tag.endswith("svg")
        assert b"<script" not in v.resolve(h, refs["html"])[1]
        data = json.loads(v.resolve(h, refs["json"])[1])
        assert data["assessment"]["nodes"]["outcome"]["assessment"] == "UNKNOWN"
        assert not data["assessment"]["acceptance_granted"]
        with pytest.raises(Fault, match="INVALID_URN"):
            v.resolve(h, "file:///fake")
        with v.db:
            v.db.execute("UPDATE blobs SET body=? WHERE fmt='html'", (b"changed",))
        with pytest.raises(Fault, match="ARTIFACT_DRIFT"):
            v.resolve(h, refs["json"])
        with pytest.raises(Fault, match="ARTIFACT_DRIFT"):
            v.save(h, "c-01", 2)
    with pytest.raises(Fault, match="FOREIGN_VAULT"):
        Vault(db)


async def test_manifest_corruption(frame):
    with contextlib.closing(Hub()) as h, contextlib.closing(Vault(":memory:")) as v:
        async with h.running():
            h.submit(frame)
            await h.wait("c-01", "m1")
        m = v.save(h, "c-01", 2)
        with v.db:
            v.db.execute("UPDATE views SET manifest='{}'")
        with pytest.raises(Fault, match="VIEW_DRIFT"):
            v.resolve(h, m["urn"])


async def test_api_projection_d1(frame):
    with contextlib.closing(Hub()) as h, contextlib.closing(Vault(":memory:")) as v:
        async with (
            h.running(),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=create(h, vault=v)), base_url="http://testserver"
            ) as c,
        ):
            await c.post("/v1/messages", json=candidate(frame))
            await h.wait("c-01", "m1")
            p = (await c.get("/v1/conversations/c-01/d1/m1")).json()
            a = (await c.post("/v1/conversations/c-01/d1/m1/compare", json=response(p))).json()
            assert a["classification"] == "REVIEW_ONLY" and h.height("c-01") == 2
            view = (await c.post("/v1/conversations/c-01/views/2")).json()
            uri = view["views"][view["urn"]]["representations"]["html"]
            rendered = await c.get("/v1/artifacts/" + uri)
            assert (
                rendered.status_code == 200
                and "default-src 'none'" in rendered.headers["content-security-policy"]
            )
            assert (await c.get("/v1/history-anchor")).json() == anchor(h)
            assert (await c.post("/v1/observations/guard", json={})).json()["model_ref"] == "d1:3b"


async def test_switched_grpc_and_ws(frame):
    async with (
        lab() as (addr, port),
        httpx.AsyncClient(base_url="http://" + addr, trust_env=False) as c,
    ):
        await c.post("/v1/messages", json=frame)
        seq = []

        async def receive(r):
            seq.append(r["seq"])
            return False

        async with asyncio.timeout(7):
            for grpc_port in [port, None]:
                await follower.follow(
                    "switch", "c-01", receive, port=int(addr.split(":")[1]), grpc_port=grpc_port
                )
        assert seq == [1, 2]


async def test_mismatched_wire_body(frame, monkeypatch):
    async with (
        lab() as (addr, _),
        httpx.AsyncClient(base_url="http://" + addr, trust_env=False) as c,
    ):
        await c.post("/v1/messages", json=frame)
        original = follower.connector

        @contextlib.asynccontextmanager
        async def altered(host, g):
            async with original(host, g) as stream:

                class Change:
                    send = stream.send

                    async def recv(self):
                        row = json.loads(await stream.recv())
                        row["actor_id"] = "different"
                        return encode(row)

                yield Change()

        monkeypatch.setattr(follower, "connector", altered)

        async def receive(row):
            pytest.fail("unconfirmed event reached consumer")

        with pytest.raises(Fault, match="WIRE_DRIFT"):
            await asyncio.wait_for(
                follower.follow("proof", "c-01", receive, port=addr.split(":")[1]), 5
            )
        assert (await c.get("/v1/checkpoints/proof/c-01")).json()["after"] == 0


@pytest.mark.parametrize(
    "part", ["input/invoices.json", "input/products.json", "generated/views.gbnf"]
)
def test_real_atlas_sources(tmp_path, part):
    import shutil

    from tools.urn_demo import ROOT, source

    dest = tmp_path / "ref"
    shutil.copytree(ROOT / "samples/faktury", dest)
    cat = source(dest)
    assert cat.status() == "PIN_MATCH" and len(cat.views) == 2 and len(cat.extras) == 3
    target = dest / "projection" / part
    target.write_bytes(target.read_bytes() + b" ")
    assert cat.status() == "EXTRA_DRIFT"
    with pytest.raises(Fault):
        source(dest)


async def test_real_demo(tmp_path):
    from hashlib import sha256

    from tools.urn_demo import demo

    dest = tmp_path / "view"
    urn = await demo(dest)
    view = json.loads((dest / "view.json").read_bytes())
    m = json.loads((dest / "manifest.json").read_bytes())
    assert view["referenced_views"][0]["uri"] == "urn:example:dockuri:view:invoices:v1"
    assert view["assessment"]["counts"] == {"PASS": 2, "UNKNOWN": 1, "FAIL": 0}
    assert json.loads((dest / "d1-observation.json").read_bytes())["verified"] is False
    for fmt, k in m["views"][urn]["representations"].items():
        assert (
            sha256((dest / ("view." + fmt)).read_bytes()).hexdigest() == m["artifacts"][k]["sha256"]
        )
    with pytest.raises(FileExistsError):
        await demo(dest)


async def test_grpc_dropped_stream(frame, monkeypatch):
    async with (
        lab() as (addr, port),
        httpx.AsyncClient(base_url="http://" + addr, trust_env=False) as c,
    ):
        await c.post("/v1/messages", json=frame)
        original = follower.connector
        count = []

        @contextlib.asynccontextmanager
        async def broken(host, g):
            count.append(g)
            async with original(host, g) as stream:

                class Drop:
                    send = stream.send
                    first = True

                    async def recv(self):
                        if len(count) == 1 and not self.first:
                            raise ConnectionResetError("synthetic transport loss")
                        self.first = False
                        return await stream.recv()

                yield Drop()

        monkeypatch.setattr(follower, "connector", broken)
        rows = []

        async def receive(row):
            rows.append(row["seq"])
            return row["seq"] < 2

        await asyncio.wait_for(
            follower.follow(
                "recover", "c-01", receive, port=addr.split(":")[1], grpc_port=port, backoff=0.01
            ),
            6,
        )
        assert count == [port, port] and rows == [1, 2]


async def test_interrupt_vault_write_is_atomic(frame):
    import sqlite3

    with contextlib.closing(Hub()) as h, contextlib.closing(Vault(":memory:")) as v:
        async with h.running():
            h.submit(frame)
            await h.wait("c-01", "m1")
        v.db.execute(
            "CREATE TRIGGER stop_write BEFORE INSERT ON blobs WHEN NEW.fmt='html' BEGIN SELECT RAISE(ABORT,'pause'); END"
        )
        with pytest.raises(sqlite3.IntegrityError):
            v.save(h, "c-01", 2)
        assert not v.db.execute("SELECT * FROM views").fetchall()
        assert not v.db.execute("SELECT * FROM blobs").fetchall()


def test_no_execution_code_in_native_ports():
    import ast
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    forbidden = {
        "os",
        "urllib",
        "httpx",
        "socket",
        "subprocess",
        "requests",
        "grpc",
        "websockets",
        "importlib",
    }
    for p in (root / "duplex").glob("native_*.py"):
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Import):
                assert not any(a.name.split(".")[0] in forbidden for a in n.names)
            if isinstance(n, ast.ImportFrom):
                assert (n.module or "").split(".")[0] not in forbidden
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
                assert n.func.id not in {"exec", "eval", "__import__"}


def test_back_to_back_native_ambiguity():
    from duplex import native_decision_d1 as envelope
    from duplex import native_doctor as doctor

    assert envelope._short_option_key("evidence:one-two") == "one_two"
    with pytest.raises(doctor.UriBusD1Error):
        doctor._check_prediction({"status": "unavailable"}, "a", {"a": "id"}, "d1:2b")
    with pytest.raises(ValueError):
        envelope._validate_probabilities({"k": True}, {"k"})


@pytest.mark.parametrize("flaw", ["duplicate", "missing", "mutated", "conflict", "grant", "secret"])
def test_guard_doctor_event_join(tmp_path, flaw):
    from duplex.log_check import inspect
    from duplex.native_events import ZERO_HASH, canonical_hash, make_event

    def make(seq, previous):
        return make_event(
            event_id=f"event:lab-{seq}",
            event_type="guard.observation",
            severity="INFO",
            mode="PLAN",
            outcome="OBSERVED",
            subject_ref="urn:example:lab",
            subject_state="ready",
            sequence=seq,
            previous_hash=previous,
            occurred_at="2026-12-30T09:00:00Z",
        )

    first = make(1, ZERO_HASH)
    last = make(2, first["eventHash"])
    seq = [first, last]
    if flaw == "duplicate":
        seq.append(first)
    if flaw == "missing":
        seq = [last]
    if flaw == "mutated":
        last["outcome"] = "FAILED"
    if flaw == "conflict":
        last["eventId"] = first["eventId"]
        last.pop("eventHash")
        last["eventHash"] = canonical_hash(last)
    if flaw == "grant":
        last["execution_authority"] = True
    if flaw == "secret":
        last["secretMaterialIncluded"] = True
    p = tmp_path / "log.jsonl"
    p.write_text("\n".join(map(encode, seq)))
    if flaw == "duplicate":
        raw = p.read_bytes()
        with pytest.raises(Fault, match="GUARD_DOCTOR_SOURCE_MISMATCH"):
            inspect(p)
        r = inspect(p, diagnostic=True)
        assert (
            r["native_schema"] == "FAIL"
            and r["source_pattern_errors"] == 3
            and raw == p.read_bytes()
        )
        assert r["unique"] == 2 and r["duplicates"] == 1 and not r["verified"]
    else:
        expected = {
            "missing": "LOG_GAP",
            "mutated": "LOG_DIGEST",
            "conflict": "LOG_ID_CONFLICT",
            "grant": "LOG_PROFILE",
            "secret": "LOG_PROFILE",
        }
        with pytest.raises(Fault, match=expected[flaw]):
            inspect(p, diagnostic=True)
