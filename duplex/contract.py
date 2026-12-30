"""Versioned wire contract. Pure data only. No path, URL or tool resolution."""

import hashlib
import json
import re
from importlib.resources import files
from typing import Annotated, Literal

from markdown_it import MarkdownIt
from pydantic import BaseModel, ConfigDict, Field, model_validator

LIMIT = 262144
ID = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}$")]
PROJECTS = {
    x["repo"]
    for x in json.loads(files("duplex").joinpath("projects.json").read_text(encoding="utf-8"))
}


class Fault(ValueError):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def encode(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def digest(x):
    return hashlib.sha256(x.encode("utf8")).hexdigest()


def pairs(items):
    out = {}
    for k, v in items:
        if k in out:
            raise Fault("DUPLICATE_KEY")
        out[k] = v
    return out


def invalid(_):
    raise Fault("INVALID_NUMBER")


def parse(raw):
    try:
        if isinstance(raw, bytes):
            raw = raw.decode("utf8")
        if len(raw.encode("utf8")) > LIMIT:
            raise Fault("TOO_LARGE")
        data = json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)
        if not isinstance(data, dict):
            raise Fault("OBJECT_REQUIRED")
        encode(data).encode()
        return data
    except Fault:
        raise
    except (ValueError, TypeError, RecursionError):
        raise Fault("INVALID_JSON") from None


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, protected_namespaces=())


class Header(Strict):
    schema_: Literal["lab.registry-case/v0.1"] = Field(alias="schema")
    case_id: ID
    profile: Literal["evidence-review/v1"]
    asset: ID
    revision: int = Field(ge=1)
    question: Literal["FIND_NATIVE_BINDING"]
    execution_authority: Literal[False]
    stream: Literal["registry.jsonl"]

    @model_validator(mode="before")
    @classmethod
    def false_only(cls, v):
        if not isinstance(v, dict) or v.get("execution_authority") is not False:
            raise ValueError("authority")
        return v


Hex = Annotated[str, Field(pattern="^[0-9a-f]{64}$")]


class Record(Strict):
    id: ID
    asset: ID
    revision: int = Field(ge=1)
    kind: Literal["REPORT"]
    topic: Literal[
        "SOURCE", "BINDING", "REVIEW", "INVENTORY", "FLOW", "ADAPTER_TEST", "NATIVE_LINK"
    ]
    state: Literal["UNKNOWN", "PASS", "FAIL", "HOLD"]
    description: str | None = Field(default=None, max_length=512)
    digest: Hex | None = None
    parent: Hex | None = None
    origin: Hex | None = None

    @model_validator(mode="before")
    @classmethod
    def no_null(cls, v):
        if not isinstance(v, dict) or any(t is None for t in v.values()):
            raise ValueError("null")
        return v


class Document(Strict):
    header: Header
    records: list[Record] = Field(max_length=1024)

    @model_validator(mode="after")
    def unique(self):
        if len(set(r.id for r in self.records)) != len(self.records):
            raise ValueError("duplicate evidence id")
        return self


def wire(obj):
    return obj.model_dump(by_alias=True, exclude_none=True)


class Lookup(Strict):
    schema_: Literal["lab.registry-lookup/v1"] = Field(alias="schema")
    case_id: ID
    tokens: list[Annotated[str, Field(pattern=r"^[\w.-]{1,48}$")]] = Field(
        default_factory=list, max_length=24
    )
    entry_id: str | None = Field(default=None, min_length=1, max_length=256)
    system: ID | None = None
    kind: ID | None = None

    @model_validator(mode="after")
    def require_filter(self):
        if not (self.tokens or self.entry_id or self.system or self.kind):
            raise ValueError("filter required")
        return self


class Frame(Strict):
    version: Literal["registry.duplex/1"]
    project: str
    registry_id: ID
    registry_revision: ID
    conversation_id: ID
    message_id: ID
    actor_id: ID
    kind: Literal["ask", "reply"]
    reply_to: ID | None = None
    model: Literal["registry-auto", "registry-rules", "registry-lookup"] = "registry-auto"
    document: Document | Lookup | str

    @model_validator(mode="after")
    def check(self):
        if self.project not in PROJECTS:
            raise ValueError("project")
        if self.kind == "reply" and not self.reply_to:
            raise ValueError("parent")
        if self.message_id.startswith("srv:"):
            raise ValueError("reserved")
        return self


class Cursor(Strict):
    conversation_id: ID
    after: int = Field(default=0, ge=0, le=2**63 - 1)


def document(x):
    if isinstance(x, (Document, Lookup)):
        return x, {"format": "ast", "digest": digest(encode(wire(x)))}
    if "\r" in x or "\x00" in x or x.startswith("\ufeff"):
        raise Fault("REQUIRE_UTF8_LF")
    lines = x.split("\n")
    payload = {}
    sources = []
    selectors = {"json file=registry.json": "header", "jsonl file=registry.jsonl": "records"}
    for t in MarkdownIt("commonmark").parse(x):
        if t.type != "fence" or t.level != 0:
            continue
        info = t.info.strip()
        if info not in selectors:
            if "file=registry." in info:
                raise Fault("UNKNOWN_BLOCK")
            continue
        key = selectors[info]
        if key in payload:
            raise Fault("AMBIGUOUS_BLOCK")
        start, end = t.map
        if not (t.markup.startswith("~~~") or t.markup.startswith(chr(96) * 3)):
            raise Fault("FENCE")
        if (
            not lines[start].startswith(t.markup)
            or not re.fullmatch(
                re.escape(t.markup[0]) + "{" + str(len(t.markup)) + ",} *", lines[end - 1]
            )
            or end < start + 2
        ):
            raise Fault("UNCLOSED_OR_INDENTED")
        raw = "\n".join(lines[start + 1 : end - 1]) + "\n"
        if raw != t.content:
            raise Fault("BYTE_DRIFT")
        sources.append({"role": key, "lines": [start + 2, end - 1], "sha256": digest(raw)})
        if key == "header":
            payload[key] = parse(raw)
        else:
            rows = raw[:-1].split("\n")
            if len(rows) > 1024:
                raise Fault("ROW_LIMIT")
            payload[key] = []
            for i, line in enumerate(rows, 1):
                try:
                    payload[key].append(parse(line))
                except Fault as e:
                    raise Fault("JSONL_LINE_" + str(i) + "_" + e.code) from None
    if len(payload) != 2:
        raise Fault("MISSING_BLOCK")
    if payload["header"].get("schema") != "lab.registry-case/v0.1":
        raise Fault("UNKNOWN_VERSION")
    return Document.model_validate(payload), {
        "format": "markdown",
        "digest": digest(x),
        "blocks": sources,
    }
