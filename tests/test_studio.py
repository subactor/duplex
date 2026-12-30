from __future__ import annotations

import ast
import contextlib
import json
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import httpx
import jsonschema
import pytest
import yaml

from duplex.contract import Fault, encode, parse, wire
from duplex.core import Hub
from studio.archive import Archive
from studio.flow import Brief, Build, Intent, compare, interpret, preview, propose
from studio.ports import completion, decode
from studio.registry import Registry
from studio.server import app_for
from tools.pc_audit import main_audit

ROOT = Path(__file__).resolve().parents[1]


def read(n):
    return json.loads((ROOT / n).read_bytes())


def example():
    return read("examples/studio.json")


def make(reg, flow="portal", drafts=None, **change):
    return Build.model_validate(
        dict(
            schema="lab.preview/v1",
            registry_revision=reg.revision,
            flow=flow,
            brief=dict(example(), **change),
            drafts=drafts or [],
        )
    )


@pytest.fixture
def reg():
    return Registry(ROOT / "registry", ROOT / "samples/faktury")


@pytest.fixture
def copied(tmp_path):
    return shutil.copytree(ROOT / "registry", tmp_path / "registry")


def test_compose_official_schema():
    doc = yaml.safe_load((ROOT / "compose.yaml").read_text())
    jsonschema.Draft202012Validator(read("verification/compose-spec.json")).validate(doc)
    service = doc["services"]["studio"]
    assert (
        service["ports"] == ["127.0.0.1:8045:8045"]
        and service["user"] != "root"
        and service["read_only"]
    )
    assert service["cap_drop"] == ["ALL"] and not service.get("privileged")
    assert "docker.sock" not in str(doc)
    assert all(v.get("read_only") for v in service["volumes"] if v["type"] == "bind")


def test_integrated_inputs(reg):
    b = preview(reg, make(reg))
    assert b == read("demo/portal/portfolio.json")
    assert (
        b["execution_authority"] is False
        and b["assessment"]["nodes"]["review"]["assessment"] == "UNKNOWN"
    )
    assert b["identity"]["source"]["uri"] == "urn:example:dockuri:view:invoices:v1"
    assert {a["format"] for a in b["artifacts"].values()} == {"html", "svg", "dsl", "js", "py"}
    assert ET.fromstring(b["artifacts"]["graphic"]["content"]).tag.endswith("svg")
    assert len(preview(reg, make(reg, "brief"))["artifacts"]) == 2


def test_model_choice_is_only_a_proposal(reg):
    brief = Brief.model_validate(example())
    answer = read("examples/decision-synthetic.json")
    assert propose(reg, brief) == read("demo/decision.json")
    result = compare(reg, brief, answer)
    assert result["proposed_graph"]["id"] == "portal" and not result["automatic_transition"]
    assert not result["execution_authority"] and result["intent_match"]
    with pytest.raises(Fault, match="D1_STALE"):
        compare(reg, Brief.model_validate(dict(example(), intent="other")), answer)
    assert compare(reg, brief, None)["candidate_id"] is None


def test_stt_no_free_text(reg):
    v = read("examples/voice.json")
    r = interpret(reg, Intent.model_validate(v))
    assert not r["automatic_transition"] and r["eligible"] == ["portal"]
    assert interpret(reg, Intent.model_validate(dict(v, provider="other")))["eligible"] == []
    with pytest.raises(ValueError):
        Intent.model_validate(dict(v, prompt="untyped"))
    assert preview(reg, make(reg))["speech"]["state"] == "DRAFT"


def test_writer_join(reg):
    a = read("examples/author-synthetic.json")
    b = preview(reg, make(reg, drafts=[a]))
    original = preview(reg, make(reg))
    assert [n for n in b["artifacts"] if b["artifacts"][n] != original["artifacts"][n]] == ["web"]
    assert b["artifacts"]["web"]["origin"] == "provided_draft"
    assert b == read("demo/authored/portfolio.json")


@pytest.mark.parametrize(
    "flaw", ["stale", "wrong-author", "extra", "duplicate", "other-case", "different-parent"]
)
def test_stale_draft_rejected(reg, flaw):
    a = read("examples/author-synthetic.json")
    args = [a]
    if flaw == "stale":
        a["request_sha256"] = "0" * 64
    if flaw == "wrong-author":
        a["author"] = "checker"
    if flaw == "extra":
        a["execute"] = True
    if flaw == "duplicate":
        args.append(a)
    if flaw == "different-parent":
        q = next(x for x in preview(reg, make(reg))["requests"] if x["node"] == "spec")
        args.append(dict(a, node="spec", author=q["author"], request_sha256=q["request_sha256"]))
    with pytest.raises(ValueError):
        preview(reg, make(reg, drafts=args, **({"case_id": "new"} if flaw == "other-case" else {})))


@pytest.mark.parametrize(
    "flaw",
    [
        "cycle",
        "unbound",
        "duplicate",
        "agent-url",
        "grant",
        "unknown-author",
        "review-as-writer",
        "mismatch",
        "unknown-reference",
    ],
)
def test_bad_flow(copied, flaw):
    p = copied / "packages/portal.json"
    d = json.loads(p.read_bytes())
    node = d["nodes"][0]
    if flaw == "cycle":
        node["needs"] = ["web"]
    if flaw == "unbound":
        node["needs"] = ["undefined"]
    if flaw == "duplicate":
        d["nodes"].append(node)
    if flaw == "agent-url":
        d["url"] = "disabled"
    if flaw == "grant":
        d["execution_authority"] = True
    if flaw == "unknown-author":
        node["author"] = "missing"
    if flaw == "review-as-writer":
        node["author"] = "checker"
    if flaw == "mismatch":
        d["design"] = "models"
    if flaw == "unknown-reference":
        d["reference"] = "urn:example:dockuri:view:foo:v1"
    p.write_text(encode(d))
    with pytest.raises(ValueError):
        Registry(copied, candidate=True)


def test_add_flow_without_new_code(copied):
    old = Registry(copied)
    flow = read("registry/packages/brief.json")
    p = copied / "packages/brief-local.json"
    p.write_text(encode(dict(flow, id="brief-local", label="Karta testowa")))
    with pytest.raises(Fault, match="PACKAGE_DRIFT"):
        old.verify()
    with pytest.raises(Fault, match="LOCK_DRIFT"):
        Registry(copied)
    new = Registry(copied, candidate=True)
    (copied / "registry.lock.json").write_text(json.dumps(new.lock))
    reg = Registry(copied, expected=new.revision)
    assert preview(reg, make(reg, "brief-local"))["graph"]["id"] == "brief-local"
    with pytest.raises(Fault, match="STALE_REGISTRY"):
        preview(reg, make(old))
    with pytest.raises(Fault, match="LOCK_PIN"):
        Registry(copied, expected=old.revision)


def test_templates_no_dynamic_execution(reg):
    title = 'Maria <tag> & "Jan"'
    b = preview(reg, make(reg, title=title, summary='{{title}} | <span> | "quote"'))
    a = b["artifacts"]
    assert "<tag>" not in a["web"]["content"] and "{{title}}" in a["web"]["content"]
    assert ET.fromstring(a["graphic"]["content"])[0].text == title
    assert parse(a["spec"]["content"])["title"] == title
    assert len(ast.parse(a["reader"]["content"]).body) == 2
    assert "<span>" not in a["module"]["content"]


@pytest.mark.parametrize("flaw", ["tools", "wrong-model", "partial", "unknown", "ok"])
def test_chat_adapter(reg, flaw):
    req = make(reg)
    c = completion(reg, req, "web")
    draft = read("examples/author-synthetic.json")
    assert "tools" not in c and c["response_format"]["type"] == "json_schema"
    result = {"role": "assistant", "content": encode(draft)}
    raw = {"model": c["model"], "choices": [{"message": result, "finish_reason": "stop"}]}
    if flaw == "tools":
        result["tool_calls"] = []
    if flaw == "wrong-model":
        raw["model"] = "other"
    if flaw == "partial":
        raw["choices"][0]["finish_reason"] = "length"
    if flaw == "unknown":
        result["content"] = '{"field":"unknown"}'
    if flaw == "ok":
        assert decode(reg, req, "web", raw) == draft
    else:
        with pytest.raises(ValueError):
            decode(reg, req, "web", raw)


def test_roundtrip(reg, tmp_path):
    p = tmp_path / "local.db"
    with contextlib.closing(Archive(p)) as arc:
        b = arc.save(reg, make(reg))
        assert b == arc.save(reg, make(reg)) and arc.recent(reg) == [b["urn"]]
    with contextlib.closing(Archive(p)) as arc:
        assert arc.read(reg, b["urn"]) == b
        for a in b["artifacts"].values():
            assert arc.read(reg, a["urn"]) == a
        with arc.db:
            arc.db.execute("UPDATE portfolio SET body='{}'")
        with pytest.raises(Fault, match="ARCHIVE_DRIFT"):
            arc.read(reg, b["urn"])


async def test_gui_and_api(reg):
    with contextlib.closing(Hub()) as hub, contextlib.closing(Archive(":memory:")) as arc:
        app = app_for(reg, arc, hub)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://testserver"
        ) as c:
            response = await c.get("/")
            assert (
                response.status_code == 200
                and "Registry Studio" in response.text
                and "script-src 'self'" in response.headers["content-security-policy"]
            )
            assert "innerHTML" not in (await c.get("/studio/app.js")).text
            assert (await c.get("/studio/style.css")).status_code == 200
            for path in ("/favicon.ico", "/studio/icon.svg"):
                icon = await c.get(path)
                assert icon.status_code == 200 and icon.headers["content-type"].startswith("image/svg+xml")
            assert 'href="/studio/icon.svg"' in (await c.get("/")).text
            assert len((await c.get("/studio/index")).json()["flows"]) == 2
            assert (await c.get("/studio/graphs/portal")).json()["kind"] == "dependency"
            req = wire(make(reg))
            assert (
                await c.post(
                    "/studio/preview", json=req, headers={"origin": "http://other.invalid"}
                )
            ).status_code == 403
            assert (await c.post("/studio/preview", content=b"{}")).status_code == 415
            before = (await c.post("/studio/preview", json=req)).json()
            assert arc.recent(reg) == []
            assert (await c.post("/studio/archive", json=req)).json() == before
            assert (await c.get("/studio/archive/" + before["urn"])).json() == before
            assert (await c.post("/studio/writers/web/request", json=req)).json()[
                "model"
            ] == "local-view-writer"
            assert (
                await c.post(
                    "/studio/compare",
                    json={"brief": example(), "answer": read("examples/decision-synthetic.json")},
                )
            ).json()["candidate_id"] == "portal"
            assert (await c.post("/studio/voice", json=read("examples/voice.json"))).json()[
                "classification"
            ] == "REVIEW_ONLY"
            assert hub.depth == 0


def test_pc_inventory_no_execution(tmp_path):
    p = tmp_path / "guard-agent/guard_agent"
    p.mkdir(parents=True)
    f = p / "d1_advisor.py"
    f.write_text("raise RuntimeError('forbidden')")
    snap = main_audit(subactor=tmp_path)
    assert any(r["status"] == "SOURCE_CHANGED" for r in snap["sources"])
    assert not snap["writes"] and not snap["execution_authority"]
