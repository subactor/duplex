"""Immutable data packages. No code loading from a registry or resolving external URIs."""

from __future__ import annotations

import hashlib
import json
import re
from importlib.resources import files
from pathlib import Path
from typing import Annotated, Literal

from jsonschema import Draft202012Validator
from pydantic import Field, TypeAdapter, model_validator

from duplex.contract import Fault, Strict, digest, encode, parse, wire
from duplex.registry import Catalog, load

Key = Annotated[str, Field(pattern=r"^[a-z][a-z0-9-]{0,47}$")]
Label = Annotated[str, Field(min_length=1, max_length=96, pattern=r"^[^\x00-\x1f\x7f]+$")]
Kind = Literal["svg", "html", "js", "py", "dsl"]
FLOW_CHECK = Draft202012Validator(
    json.loads(files("studio").joinpath("workflow_graph.schema.json").read_bytes())
)
PIN = "sha256:3ea2f6b0735a1057a609eac34fee42c5ab5809290db18f714331fbf30df2c2b5"


class Package(Strict):
    schema_: Literal["lab.package/v1"] = Field(alias="schema")
    id: Key
    version: str = Field(pattern=r"^[0-9]+\.[0-9]+\.[0-9]+$")
    execution_authority: Literal[False]

    @model_validator(mode="before")
    @classmethod
    def guard(cls, value):
        if not isinstance(value, dict) or value.get("execution_authority") is not False:
            raise Fault("PACKAGE_AUTHORITY")
        return value


class Role(Strict):
    role: Literal["decision", "writer", "stt", "tts", "critic", "retrieval"]
    family: Literal["d1", "llm", "slm", "stt", "tts", "rules"]
    contract: Literal[
        "lab.d1-packet/v1",
        "lab.draft/v1",
        "lab.intent/v1",
        "lab.speech/v1",
        "lab.review/v1",
        "lab.retrieval/v1",
    ]
    model_ref: Label

    @model_validator(mode="after")
    def consistent(self):
        required = {
            "decision": ("lab.d1-packet/v1", ["d1"]),
            "writer": ("lab.draft/v1", ["llm", "slm", "rules"]),
            "stt": ("lab.intent/v1", ["stt"]),
            "tts": ("lab.speech/v1", ["tts"]),
            "critic": ("lab.review/v1", ["llm", "rules", "slm"]),
            "retrieval": ("lab.retrieval/v1", ["slm", "rules"]),
        }
        c, f = required[self.role]
        if (
            self.contract != c
            or self.family not in f
            or (self.role == "decision" and self.model_ref != "d1:2b")
        ):
            raise Fault("ROLE_CONTRACT")
        return self


class Models(Package):
    kind: Literal["models"]
    ports: dict[Key, Role] = Field(min_length=1, max_length=32)


class Asset(Strict):
    format: Kind
    file: str = Field(pattern=r"^[a-z][a-z0-9-]{0,47}\.txt$")
    max_bytes: int = Field(ge=128, le=16384)


class Design(Package):
    kind: Literal["design"]
    templates: dict[Key, Asset] = Field(min_length=1, max_length=32)
    accents: dict[Key, Annotated[str, Field(pattern=r"^#[0-9a-f]{6}$")]] = Field(
        min_length=1, max_length=12
    )


class Node(Strict):
    id: Key
    template: Key
    author: Key
    needs: list[Key] = Field(max_length=8)


class Flow(Package):
    kind: Literal["flow"]
    label: Label
    purpose: Key
    accent: Key
    design: Key
    models: Key
    decision: Key
    reviewer: Key
    retrieval: Key
    stt: Key
    tts: Key
    reference: str = Field(pattern=r"^urn:example:dockuri:view:[a-z0-9._-]+:v[0-9]+$")
    nodes: list[Node] = Field(min_length=1, max_length=16)


PACKAGE = TypeAdapter(Annotated[Models | Design | Flow, Field(discriminator="kind")])


def checksum(data):
    return hashlib.sha256(data).hexdigest()


def inventory(path):
    base = Path(path).absolute()
    if not base.is_dir() or base.resolve() != base:
        raise Fault("PACKAGE_PATH")
    blobs = {}
    for folder, suffix in (("packages", "json"), ("templates", "txt")):
        d = base / folder
        if d.is_symlink() or not d.is_dir():
            raise Fault("PACKAGE_PATH")
        for p in sorted(d.iterdir()):
            if (
                not re.fullmatch(r"[a-z][a-z0-9-]{0,47}\." + suffix, p.name)
                or p.is_symlink()
                or not p.is_file()
                or len(blobs) >= 64
            ):
                raise Fault("UNREGISTERED_FILE")
            raw = load(p)
            if len(raw) > 32768:
                raise Fault("PACKAGE_BUDGET")
            blobs[folder + "/" + p.name] = raw
    return blobs


def lock(blobs):
    return {
        "schema": "lab.package-lock/v1",
        "sha256": {k: checksum(v) for k, v in sorted(blobs.items())},
        "views_pin": PIN,
        "execution_authority": False,
    }


class Registry:
    def __init__(self, root="registry", ref="samples/faktury", *, candidate=False, expected=None):
        self.root = Path(root).absolute()
        self.ref = Path(ref).absolute()
        self.candidate = candidate
        self.blobs = inventory(self.root)
        self.lock = lock(self.blobs)
        self.revision = digest(encode(self.lock))
        if expected is not None and expected != self.revision:
            raise Fault("LOCK_PIN")
        p = self.ref / "projection/generated/views.json"
        self.catalog = Catalog(
            p,
            Path(str(p) + ".meta.json"),
            self.ref / "projection/views.registry.policy",
            expected_pin=PIN,
            root=self.ref,
        )
        self.sources = {v["uri"]: v for v in self.catalog.views.values()}
        self.packages = {}
        self.flows = {}
        self.texts = {}
        seen = set()
        for name, raw in self.blobs.items():
            if not name.startswith("packages/"):
                continue
            pkg = PACKAGE.validate_python(parse(raw))
            if name != "packages/" + pkg.id + ".json" or pkg.id in self.packages:
                raise Fault("PACKAGE_ID")
            self.packages[pkg.id] = pkg
            if isinstance(pkg, Flow):
                self.flows[pkg.id] = pkg
            if isinstance(pkg, Design):
                for a in pkg.templates.values():
                    fn = "templates/" + a.file
                    if fn not in self.blobs:
                        raise Fault("MISSING_TEMPLATE")
                    seen.add(fn)
                    s = self.blobs[fn].decode("utf-8")
                    if len(s.encode()) > a.max_bytes or not s.strip():
                        raise Fault("TEMPLATE_SIZE")
                    clean = re.sub(
                        r"\{\{(title|summary|accent|source|case|title_json|summary_json|source_json|case_json)\}\}",
                        "",
                        s,
                    )
                    if "{{" in clean or "}}" in clean:
                        raise Fault("TEMPLATE_SLOT")
                    self.texts[a.file] = s
        if seen != {k for k in self.blobs if k.startswith("templates/")}:
            raise Fault("ORPHAN_TEMPLATE")
        if not 2 <= len(self.flows) <= 13:
            raise Fault("FLOW_COUNT")
        self.graphs = {f: self.compile(v) for f, v in self.flows.items()}
        self.verify()

    def verify(self):
        if inventory(self.root) != self.blobs:
            raise Fault("PACKAGE_DRIFT")
        if not self.candidate and encode(parse(load(self.root / "registry.lock.json"))) != encode(
            self.lock
        ):
            raise Fault("LOCK_DRIFT")
        if self.catalog.status() != "PIN_MATCH":
            raise Fault("SOURCE_DRIFT")

    def compile(self, f):
        m = self.packages.get(f.models)
        d = self.packages.get(f.design)
        if (
            not isinstance(m, Models)
            or not isinstance(d, Design)
            or f.accent not in d.accents
            or f.reference not in self.sources
        ):
            raise Fault("FLOW_BINDING")
        for role in ["decision", "retrieval", "tts", "stt"]:
            port = m.ports.get(getattr(f, role))
            if not port or port.role != role:
                raise Fault("PORT_ROLE")
        if f.reviewer not in m.ports or m.ports[f.reviewer].role != "critic":
            raise Fault("PORT_ROLE")
        nodes = {n.id: n for n in f.nodes}
        if len(nodes) != len(f.nodes):
            raise Fault("DUPLICATE_NODE")
        out = []
        edges = []
        done = set()
        while len(done) < len(nodes):
            ready = sorted(k for k, n in nodes.items() if k not in done and set(n.needs) <= done)
            if not ready:
                raise Fault("CYCLE_OR_MISSING_NODE")
            for k in ready:
                n = nodes[k]
                if len(set(n.needs)) != len(n.needs):
                    raise Fault("DUPLICATE_EDGE")
                if (
                    n.author not in m.ports
                    or m.ports[n.author].role != "writer"
                    or n.template not in d.templates
                ):
                    raise Fault("NODE_BINDING")
                uri = f"urn:example:duplex:template:{d.id}:{d.version}:{n.template}"
                out.append(
                    {
                        "id": k,
                        "kind": "artifact",
                        "operation": "preview",
                        "uri": uri,
                        "depends_on": n.needs,
                        "payload": {
                            "author": n.author,
                            "format": d.templates[n.template].format,
                            "execution_authority": False,
                        },
                    }
                )
                edges.extend({"from": x, "to": k, "type": "data"} for x in n.needs)
                done.add(k)
        graph = {"id": f.id, "version": 1, "kind": "dependency", "nodes": out, "edges": edges}
        if not FLOW_CHECK.is_valid(graph):
            raise Fault("URI2FLOW_SCHEMA")
        return graph

    def index(self):
        self.verify()
        return {
            "schema": "lab.index/v1",
            "revision": self.revision,
            "source_registry": self.catalog.id,
            "source_revision": self.catalog.revision,
            "packages": [
                {"id": p.id, "version": p.version, "kind": p.kind} for p in self.packages.values()
            ],
            "flows": [wire(f) for f in self.flows.values()],
            "execution_authority": False,
        }
