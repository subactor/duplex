"""Plan and project typed documents. No executable graph, prompts, tool calls or eval."""

from __future__ import annotations

import html
import json
import re
from typing import Annotated, Literal

from pydantic import Field, model_validator

from duplex.contract import PROJECTS, Fault, Hex, Strict, digest, encode, parse, wire
from duplex.d1 import check_answer, choice_packet
from duplex.native_graph import evaluate

from .registry import Key, checksum

Title = Annotated[str, Field(min_length=1, max_length=39, pattern=r"^[^\x00-\x1f\x7f]+$")]
Summary = Annotated[str, Field(min_length=1, max_length=420, pattern=r"^[^\x00-\x1f\x7f]+$")]


class Brief(Strict):
    schema_: Literal["lab.brief/v1"] = Field(alias="schema")
    case_id: Key
    project: str
    conversation_id: Key
    intent: Key
    title: Title
    summary: Summary
    locale: Literal["pl-PL"]

    @model_validator(mode="after")
    def project_registered(self):
        if self.project not in PROJECTS:
            raise Fault("UNKNOWN_PROJECT")
        return self


class Intent(Strict):
    schema_: Literal["lab.intent/v1"] = Field(alias="schema")
    conversation_id: Key
    case_id: Key
    intent: Key
    locale: Literal["pl-PL"]
    source_sha256: Hex
    confidence: float = Field(ge=0, le=1)
    provider: Key


class Draft(Strict):
    schema_: Literal["lab.draft/v1"] = Field(alias="schema")
    author: Key
    request_sha256: Hex
    node: Key
    title: Title
    summary: Summary


class Build(Strict):
    schema_: Literal["lab.preview/v1"] = Field(alias="schema")
    brief: Brief
    flow: Key
    registry_revision: Hex
    drafts: list[Draft] = Field(default_factory=list, max_length=16)


def signed_fields(fields):
    return dict(fields, request_sha256=digest(encode(fields)))


def propose(reg, brief):
    reg.verify()
    options = {}
    for i, (name, f) in enumerate(sorted(reg.flows.items()), 1):
        options[f"E{i:02}"] = {
            "id": name,
            "purpose": f.purpose,
            "source": f.reference,
            "graph_sha256": digest(encode(reg.graphs[name])),
            "kinds": [n["payload"]["format"] for n in reg.graphs[name]["nodes"]],
        }
    return choice_packet(
        {
            "project": brief.project,
            "registry_revision": reg.revision,
            "registry_id": "studio",
            "source_revision": reg.catalog.revision,
            "source_registry": reg.catalog.id,
            "conversation_id": brief.conversation_id,
            "header": {
                "case_id": brief.case_id,
                "intent": brief.intent,
                "brief_sha256": digest(encode(wire(brief))),
            },
            "options": options,
        }
    )


def compare(reg, brief, answer):
    req = propose(reg, brief)
    result = check_answer(req, answer)
    key = result["candidate_id"]
    return dict(
        result,
        decision="PROPOSE_ONLY",
        automatic_transition=False,
        proposed_graph=reg.graphs.get(key),
        intent_match=bool(key and reg.flows[key].purpose == brief.intent),
    )


def interpret(reg, intent):
    reg.verify()
    candidates = [
        f.id for f in reg.flows.values() if f.purpose == intent.intent and f.stt == intent.provider
    ]
    return {
        "schema": "lab.voice-preview/v1",
        "case_id": intent.case_id,
        "conversation_id": intent.conversation_id,
        "registry_revision": reg.revision,
        "source_sha256": intent.source_sha256,
        "eligible": sorted(candidates),
        "classification": "REVIEW_ONLY" if len(candidates) == 1 else "UNKNOWN",
        "confidence": intent.confidence,
        "execution_authority": False,
        "automatic_transition": False,
    }


def fill(template, slots, fmt):
    def value(match):
        key = match.group(1)
        if key.endswith("_json"):
            if fmt in ("html", "svg"):
                raise Fault("INVALID_SLOT_CONTEXT")
            return (
                json.dumps(slots[key[:-5]], ensure_ascii=False)
                .replace("<", r"\u003c")
                .replace(">", r"\u003e")
                .replace("\u2028", r"\u2028")
                .replace("\u2029", r"\u2029")
            )
        if fmt not in ("html", "svg"):
            raise Fault("INVALID_SLOT_CONTEXT")
        return html.escape(slots[key], quote=True)

    s = re.sub(r"\{\{([a-z_]+)\}\}", value, template)
    if fmt == "dsl":
        doc = parse(s)
        if (
            doc.get("schema") != "lab.card/v1"
            or doc.get("execution_authority") is not False
            or set(doc)
            != {"schema", "case_id", "source", "title", "summary", "execution_authority"}
        ):
            raise Fault("DSL_PROFILE")
    return s


def preview(reg, request):
    reg.verify()
    if request.registry_revision != reg.revision:
        raise Fault("STALE_REGISTRY")
    b = request.brief
    f = reg.flows.get(request.flow)
    if not f:
        raise Fault("UNKNOWN_FLOW")
    models = reg.packages[f.models].ports
    design = reg.packages[f.design]
    graph = reg.graphs[f.id]
    sources = reg.sources[f.reference]
    identity = {
        "registry_revision": reg.revision,
        "flow": f.id,
        "flow_version": f.version,
        "brief_sha256": digest(encode(wire(b))),
        "conversation_id": b.conversation_id,
        "case_id": b.case_id,
        "source": sources,
        "catalog_pin": reg.catalog.pin,
        "project": b.project,
    }
    drafts = {a.node: a for a in request.drafts}
    if len(drafts) != len(request.drafts):
        raise Fault("DUPLICATE_DRAFT")
    nodes = {n.id: n for n in f.nodes}
    if not set(drafts) <= set(nodes):
        raise Fault("UNKNOWN_NODE")
    requests = []
    outputs = {}
    evidence = {}
    checks = []
    for item in graph["nodes"]:
        name = item["id"]
        node = nodes[name]
        fmt = design.templates[node.template]
        author = node.author
        inputs = {k: outputs[k]["urn"] for k in node.needs}
        req = signed_fields(
            {
                "schema": "lab.author-request/v1",
                "identity": identity,
                "node": name,
                "author": author,
                "port": wire(models[author]),
                "template": item["uri"],
                "format": fmt.format,
                "requires": inputs,
                "content": {"title": b.title, "summary": b.summary},
                "execution_authority": False,
            }
        )
        requests.append(req)
        proposal = drafts.get(name)
        if proposal and (
            proposal.author != author or proposal.request_sha256 != req["request_sha256"]
        ):
            raise Fault("UNBOUND_DRAFT")
        src = proposal or b
        slots = {
            "title": src.title,
            "summary": src.summary,
            "source": f.reference,
            "case": b.case_id,
            "accent": design.accents[f.accent],
        }
        body = fill(reg.texts[fmt.file], slots, fmt.format)
        blob = body.encode()
        if len(blob) > fmt.max_bytes:
            raise Fault("ARTIFACT_BUDGET")
        descriptor = {
            "request_sha256": req["request_sha256"],
            "sha256": checksum(blob),
            "bytes": len(blob),
            "format": fmt.format,
            "origin": "provided_draft" if proposal else "local_template",
            "input_urns": inputs,
            "draft_hash": digest(encode(wire(proposal))) if proposal else None,
            "execution_authority": False,
        }
        urn = "urn:example:duplex:draft:" + digest(encode(descriptor)) + ":v1"
        outputs[name] = dict(descriptor, urn=urn, content=body)
        evidence[name] = "PASS"
        checks.append(
            {
                "id": "part:" + name,
                "label": name,
                "evidence_keys": [name],
                "depends_on": ["part:" + k for k in node.needs],
            }
        )
    checks.append(
        {
            "id": "review",
            "label": "Odbiór",
            "evidence_keys": ["independent-review"],
            "depends_on": ["part:" + k for k in outputs],
        }
    )
    graph_id = f"flow:{f.id}"
    audit = evaluate(
        dict(graph_id=graph_id, revision=reg.revision, nodes=checks),
        dict(
            graph_id=graph_id,
            revision=reg.revision,
            evidence=evidence,
            snapshot_id=identity["brief_sha256"],
        ),
    )
    payload = {
        "schema": "lab.portfolio/v1",
        "identity": identity,
        "graph": graph,
        "requests": requests,
        "artifacts": outputs,
        "ports": {
            k: wire(models[getattr(f, k)])
            for k in ("decision", "retrieval", "stt", "tts", "reviewer")
        },
        "speech": {
            "schema": "lab.speech/v1",
            "case_id": b.case_id,
            "conversation_id": b.conversation_id,
            "locale": b.locale,
            "provider": f.tts,
            "text": b.title + ". " + b.summary,
            "state": "DRAFT",
            "execution_authority": False,
        },
        "assessment": audit,
        "classification": "DRAFT",
        "verified": False,
        "execution_authority": False,
    }
    if len(encode(payload).encode()) > 240000:
        raise Fault("PORTFOLIO_BUDGET")
    reg.verify()
    return dict(payload, urn="urn:example:duplex:portfolio:" + digest(encode(payload)) + ":v1")
