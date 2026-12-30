"""dockuri/uripack, MIT. Extracted canonical, digest and Journal for offline data only.
Modified for 0.4: timestamp can be supplied for deterministic renderings. See licenses/ABOUT.txt.
"""

import hashlib
import json
import math
import time
from typing import Any

MAX_SAFE_INTEGER = 9007199254740991


class UripackError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def fail(code: str, message: str) -> None:
    raise UripackError(code, message)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(value: Any) -> bytes:
    """uripack.c14n/v1: UTF-16 sorted keys, JSON, integer-only I-JSON subset.

    This is NOT a claim to implement the full RFC8785 or the logs hash profile.
    """

    def emit(v: Any) -> str:
        if v is None:
            return "null"
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, (int, float)):
            if isinstance(v, float) and (not math.isfinite(v) or not v.is_integer()):
                fail("UPK-DATA-001", "Only safe integer numeric values are supported")
            if abs(v) > MAX_SAFE_INTEGER:
                fail("UPK-DATA-001", "Integer is outside the cross-language safe range")
            return str(int(v))
        if isinstance(v, str):
            try:
                v.encode("utf-8")
            except UnicodeEncodeError:
                fail("UPK-DATA-001", "Unpaired Unicode surrogate")
            return json.dumps(v, ensure_ascii=False)
        if isinstance(v, list):
            return "[" + ",".join(emit(x) for x in v) + "]"
        if isinstance(v, dict) and all(isinstance(k, str) for k in v):
            for k in v:
                emit(k)
            keys = sorted(v, key=lambda k: k.encode("utf-16be"))
            return "{" + ",".join(emit(k) + ":" + emit(v[k]) for k in keys) + "}"
        fail(
            "UPK-DATA-001",
            "Only JSON objects, arrays, strings, safe integers, booleans and null are supported",
        )

    return emit(value).encode("utf-8")


def digest(value: Any) -> str:
    return sha256(canonical(value))


class Journal:
    def __init__(self, plan_sha256: str):
        self.plan_sha256 = plan_sha256
        self.events: list[dict] = []

    def append(
        self, event_type: str, outcome: str, evidence_ref: str, *, timestamp: int | None = None
    ) -> dict:
        value = {
            "schema": "uripack.local-event/v1",
            "sequence": len(self.events) + 1,
            "previous_hash": self.events[-1]["event_hash"] if self.events else "0" * 64,
            "plan_sha256": self.plan_sha256,
            "timestamp": int(time.time()) if timestamp is None else timestamp,
            "event_type": event_type,
            "outcome": outcome,
            "evidence_ref": evidence_ref,
            "authoritative": False,
        }
        value["event_hash"] = digest(value)
        self.events.append(value)
        return value


def verify_chain(events: list[dict]) -> bool:
    previous = "0" * 64
    for n, event in enumerate(events, 1):
        if event.get("sequence") != n or event.get("previous_hash") != previous:
            return False
        if digest({k: v for k, v in event.items() if k != "event_hash"}) != event.get("event_hash"):
            return False
        previous = event["event_hash"]
    return True
