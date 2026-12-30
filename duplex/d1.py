"""Offline advisory projection. No client creation, model invocation or queue action."""

from __future__ import annotations

import math
import re
from typing import Literal

from pydantic import Field

from . import native_decision_d1 as envelope
from . import native_doctor, native_guard
from .contract import PROJECTS, Document, Fault, Hex, Strict, digest, encode, parse, wire


class Answer(Strict):
    schema_: Literal["lab.d1-answer/v1"] = Field(alias="schema")
    model: Literal["d1:2b"]
    request_sha256: Hex
    choice: str
    confidence: float
    probabilities: dict[str, float]


def snapshot(hub, cid, mid):
    src = hub.get(cid, mid)
    if not src or src.get("type") != "input" or src["model"] != "registry-auto":
        raise Fault("D1_NOT_ELIGIBLE")
    if hub.catalog:
        hub.catalog.verify(src)
    doc = Document.model_validate(src["document"])
    rows = [
        r for r in doc.records if (r.asset, r.revision) == (doc.header.asset, doc.header.revision)
    ]
    if any(r.topic == "NATIVE_LINK" for r in rows):
        raise Fault("D1_NOT_ELIGIBLE")
    options = sorted((r for r in rows if r.topic in ("BINDING", "REVIEW")), key=lambda r: r.id)
    if not 2 <= len(options) <= 13:
        raise Fault("D1_OPTION_COUNT")
    state = {
        k: src[k]
        for k in (
            "project",
            "registry_id",
            "registry_revision",
            "conversation_id",
            "message_id",
            "event_hash",
        )
    }
    state.update(
        header=wire(doc.header),
        source_sha256=src["source"]["digest"],
        pin=getattr(hub.catalog, "pin", None),
        options={
            f"E{i:02}": {k: v for k, v in wire(row).items() if k != "description"}
            for i, row in enumerate(options, 1)
        },
    )
    return state


def packet(hub, cid, mid):
    """Build only a typed choice over evidence IDs and ABSTAIN. No free prompt."""
    state = snapshot(hub, cid, mid)
    return choice_packet(state)


def choice_packet(state):
    """Use the same bounded choice mapper for evidence and flow identifiers."""
    criteria = {k: r["id"] for k, r in state["options"].items()}
    # Retain Subactor's short-key and abstention contract, discard its remediation prose.
    native = envelope.D1DecisionClient()
    diag = envelope.TicketDiagnosis(
        repository=state["project"],
        ticket_id=state["header"]["case_id"],
        signals=("registry_evidence",),
        blocker_detail="",
        admitted=False,
    )
    rules = [{"id": "evidence:" + k, "desc": v} for k, v in criteria.items()]
    built, table = native.build_decide_packet(diag, rules)
    if (
        built["model"] != "d1:2b"
        or built["offline"] is not True
        or any(table[k] != "evidence:" + k for k in criteria)
    ):
        raise Fault("D1_NATIVE_MISMATCH")
    opts = built["questions"][0]["options"]
    if set(opts) != set(criteria) | set(envelope.ABSTENTION_OPTIONS) or any(
        opts[k] != v for k, v in criteria.items()
    ):
        raise Fault("D1_NATIVE_MISMATCH")
    criteria.update({name: name for name in envelope.ABSTENTION_OPTIONS})
    p = {
        "schema": "lab.d1-packet/v1",
        "model": "d1:2b",
        "state": state,
        "questions": {"review": {"type": "choice", "criteria": criteria}},
        "execution_authority": False,
    }
    if len(encode(p).encode()) > 12288:
        raise Fault("D1_BUDGET")
    return dict(p, request_sha256=digest(encode(p)))


def probabilities(dist, expected):
    try:
        envelope._validate_probabilities(dist, set(expected))
    except (ValueError, TypeError, OverflowError) as e:
        raise Fault("D1_DISTRIBUTION") from e
    if (
        set(dist) != set(expected)
        or any(
            type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 1
            for v in dist.values()
        )
        or not math.isclose(math.fsum(dist.values()), 1.0, abs_tol=1e-6, rel_tol=0)
    ):
        raise Fault("D1_DISTRIBUTION")


def observe(hub, cid, mid, answer=None):
    """Rebuild from the ledger. An answer must be bound to this exact request."""
    return check_answer(packet(hub, cid, mid), answer)


def check_answer(req, answer=None):
    """Call only with a locally reconstructed request."""
    out = {
        "schema": "lab.d1-observation/v1",
        "request_sha256": req["request_sha256"],
        "classification": "UNKNOWN",
        "reason": "NO_RESPONSE",
        "candidate_id": None,
        "execution_authority": False,
        "verified": False,
    }
    if answer is None:
        return out
    a = Answer.model_validate(answer)
    if a.request_sha256 != req["request_sha256"]:
        raise Fault("D1_STALE")
    keys = req["questions"]["review"]["criteria"]
    probabilities(a.probabilities, keys)
    ranked = sorted(a.probabilities.values(), reverse=True)
    if (
        a.choice not in keys
        or a.probabilities[a.choice] != ranked[0]
        or not math.isclose(a.confidence, ranked[0], abs_tol=1e-6)
    ):
        raise Fault("D1_CHOICE")
    if a.choice in envelope.ABSTENTION_OPTIONS or ranked[0] == ranked[1]:
        return dict(out, reason="ABSTAIN")
    # Reuse Doctor's contradiction guard with local evidence IDs instead of action URIs.
    chosen = native_doctor._extract_choice({"choice": a.choice})
    native_doctor._check_prediction(
        {
            "model": a.model,
            "confidence": a.confidence,
            "probabilities": {native_doctor._QUESTION_ID: a.probabilities},
        },
        chosen,
        keys,
        "d1:2b",
    )
    return dict(
        out,
        classification="REVIEW_ONLY",
        reason="UNVERIFIED_CANDIDATE",
        candidate_id=keys[a.choice],
    )


def agent_state(profile, context):
    """Reuse the actual Doctor/Guard compactors. Do not retain native action labels."""
    native = {"doctor": native_doctor, "guard": native_guard}.get(profile)
    if not native or not isinstance(context, dict) or len(encode(context).encode()) > 32768:
        raise Fault("D1_AGENT_CONTEXT")
    # Compact only the bounded, non-textual observations. Strip error and arbitrary metadata.
    if profile == "doctor":
        summary = context.get("summary", {})
        if not isinstance(summary, dict):
            raise Fault("D1_AGENT_CONTEXT")
        subset = {
            k: context[k]
            for k in ("pr", "status", "merge_readiness", "findings_count", "repository")
            if k in context
        }
        subset["summary"] = {
            k: summary[k] for k in ("critical", "high", "low", "medium") if k in summary
        }
        if any(type(x) is not int or x < 0 for x in subset["summary"].values()):
            raise Fault("D1_AGENT_CONTEXT")
        for k in ("pr", "findings_count"):
            if k in subset and (type(subset[k]) is not int or subset[k] < 0):
                raise Fault("D1_AGENT_CONTEXT")
        if "repository" in subset and subset["repository"] not in PROJECTS:
            raise Fault("D1_AGENT_CONTEXT")
        for k in ("status", "merge_readiness"):
            if k in subset and (
                not isinstance(subset[k], str)
                or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", subset[k])
            ):
                raise Fault("D1_AGENT_CONTEXT")
    else:
        subset = {}
        for k in ("policyId", "source"):
            v = context.get(k, "unknown")
            if not isinstance(v, str) or not re.fullmatch(r"[a-zA-Z0-9_.:-]{1,64}", v):
                raise Fault("D1_AGENT_CONTEXT")
            subset[k] = v
        for k in ("tickets", "blockProposals", "observations", "notifications", "skippedInUse"):
            seq = context.get(k, [])
            if not isinstance(seq, list) or len(seq) > 256:
                raise Fault("D1_AGENT_CONTEXT")
            subset[k] = []
            for row in seq:
                kind = row.get("kind", "UNKNOWN") if isinstance(row, dict) else None
                if not isinstance(kind, str) or not re.fullmatch(r"[a-zA-Z0-9_.:-]{1,48}", kind):
                    raise Fault("D1_AGENT_CONTEXT")
                subset[k].append({"kind": kind})
    raw = native._build_d1_arguments(subset)
    q = raw["questions"][0]
    state = parse(raw["state"])
    return {
        "schema": "lab.agent-snapshot/v1",
        "profile": profile,
        "model_ref": raw["model"],
        "question_id": q["id"],
        "state": state,
        "option_count": len(q["options"]),
        "execution_authority": False,
        "verified": False,
    }
