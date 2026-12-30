"""wellmanifest.logs/event/v1 shaped cycle events. No stream append here."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Mapping

SCHEMA = "wellmanifest.logs/event/v1"
ZERO_HASH = "0" * 64


def canonical_hash(document: Mapping[str, Any]) -> str:
    payload = json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def make_event(
    *,
    event_id: str,
    event_type: str,
    severity: str,
    mode: str,
    outcome: str,
    subject_ref: str,
    subject_state: str,
    sequence: int,
    previous_hash: str,
    occurred_at: str,
    receipt_ref: str | None = None,
    extra: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    body = {
        "schema": SCHEMA,
        "eventId": event_id,
        "stream": "guard-agent",
        "sequence": sequence,
        "eventType": event_type,
        "severity": severity,
        "mode": mode,
        "occurredAt": occurred_at,
        "correlationId": "guard-agent-cycle",
        "causationId": None,
        "producer": "service:guard-agent",
        "source": "guard_agent.probe",
        "code": None,
        "subjectRef": subject_ref,
        "outcome": outcome,
        "subjectState": subject_state,
        "evidence": [],
        "inputHash": canonical_hash(extra or {"sequence": sequence}),
        "receiptRef": receipt_ref,
        "previousHash": previous_hash,
        "rawOutputIncluded": False,
        "secretMaterialIncluded": False,
    }
    body["eventHash"] = canonical_hash(body)
    return body
