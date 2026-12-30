"""Bounded evidence review. Remote decisions can only propose candidates."""

from typing import Literal

import httpx
from pydantic import Field

from .contract import ID, Document, Fault, Strict, encode, parse, wire


class Selection(Strict):
    schema_: Literal["lab.selector-result/v1"] = Field(alias="schema")
    case_id: ID
    candidate_id: ID | None


class LocalSelector:
    """Optional loopback OpenAI-compatible provider. No tools, no implicit retries."""

    def __init__(self, model, port=8080, transport=None):
        self.model = model
        self.url = f"http://127.0.0.1:{int(port)}/v1/chat/completions"
        self.transport = transport

    async def select(self, doc, rows):
        payload = {
            "schema": "lab.selector-request/v1",
            "header": wire(doc.header),
            "candidates": [wire(r) for r in rows],
            "response_schema": Selection.model_json_schema(),
        }
        if len(encode(payload).encode()) > 12288:
            raise Fault("SELECTOR_BUDGET")
        req = {
            "model": self.model,
            "temperature": 0,
            "max_tokens": 256,
            "stream": False,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "user", "content": encode(payload)}],
        }
        async with httpx.AsyncClient(trust_env=False, timeout=10, transport=self.transport) as c:
            r = await c.post(self.url, json=req)
            r.raise_for_status()
            body = parse(r.content)
            choice = body["choices"][0]
            if choice.get("finish_reason") != "stop":
                raise Fault("INCOMPLETE_MODEL")
            ans = Selection.model_validate(parse(choice["message"]["content"]))
        if ans.case_id != doc.header.case_id or (
            ans.candidate_id is not None and ans.candidate_id not in {x.id for x in rows}
        ):
            raise Fault("UNBOUND_ANSWER")
        return ans.candidate_id


class Review:
    def __init__(self, selector=None):
        self.selector = selector

    async def run(self, doc: Document, model):
        h = doc.header
        rows = [r for r in doc.records if (r.asset, r.revision) == (h.asset, h.revision)]
        native = [r for r in rows if r.topic == "NATIVE_LINK"]
        known = [r for r in native if r.state in ("FAIL", "PASS")]
        possible = [r for r in rows if r.topic in ("BINDING", "REVIEW")]
        ids = []
        status = "UNKNOWN"
        reason = "NO_EVIDENCE"
        backend = "registry-rules"
        if len({r.state for r in known}) > 1:
            status = "CONFLICT"
            reason = "CONTRADICTION"
            ids = sorted(r.id for r in known)
        elif any(r.state in ("UNKNOWN", "HOLD") for r in native):
            status = "AMBIGUOUS"
            reason = "INSUFFICIENT"
            ids = sorted(r.id for r in native)
        elif known:
            status = "EVIDENCE_FOUND"
            ids = sorted(r.id for r in known)
            reason = "NATIVE_FAILURE" if known[0].state == "FAIL" else "NATIVE_SUCCESS"
        elif possible:
            status = "AMBIGUOUS"
            reason = "INSUFFICIENT"
            if self.selector and model == "registry-auto":
                backend = self.selector.model
                candidate = await self.selector.select(doc, sorted(possible, key=lambda x: x.id))
                ids = [candidate] if candidate else []
        if len(ids) > 20:
            raise Fault("EVIDENCE_OVERFLOW")
        return {
            "schema": "lab.registry-advice/v0.1",
            "case_id": h.case_id,
            "classification": status,
            "reason": reason,
            "evidence_ids": ids,
            "execution_authority": False,
        }, backend
