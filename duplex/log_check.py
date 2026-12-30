"""Local Guard event checks. Reads a complete PLAN stream from sequence 1 only."""

import json
from datetime import datetime
from importlib.resources import files

from jsonschema import Draft202012Validator

from .contract import Fault, parse
from .native_events import ZERO_HASH, canonical_hash
from .registry import load


def inspect(path, *, diagnostic=False):
    schema = json.loads(files("duplex").joinpath("logs-event.schema.v1.json").read_bytes())
    checker = Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)
    seen = {}
    last = ZERO_HASH
    duplicates = 0
    mismatch = 0
    for raw in load(path).splitlines():
        ev = parse(raw)
        # Do not rewrite any field. Only a diagnostic report permits this single known schema discrepancy.
        errors = list(checker.iter_errors(ev))
        if (
            len(errors) == 1
            and list(errors[0].absolute_path) == ["source"]
            and errors[0].validator == "pattern"
            and ev.get("source") == "guard_agent.probe"
        ):
            if not diagnostic:
                raise Fault("GUARD_DOCTOR_SOURCE_MISMATCH")
            mismatch += 1
        elif errors:
            raise Fault("LOG_PROFILE")
        if (
            ev.get("source") not in ("guard_agent.probe", "guard.agent.probe")
            or ev.get("stream") != "guard-agent"
            or ev.get("producer") != "service:guard-agent"
            or ev.get("mode") != "PLAN"
        ):
            raise Fault("LOG_PROFILE")
        try:
            if datetime.fromisoformat(ev["occurredAt"].replace("Z", "+00:00")).tzinfo is None:
                raise ValueError()
        except ValueError:
            raise Fault("LOG_TIME") from None
        h = ev.pop("eventHash")
        if canonical_hash(ev) != h:
            raise Fault("LOG_DIGEST")
        k = ev["eventId"]
        if k in seen:
            if seen[k] != h:
                raise Fault("LOG_ID_CONFLICT")
            duplicates += 1
            continue
        if (
            type(ev["sequence"]) is not int
            or ev["sequence"] != len(seen) + 1
            or ev["previousHash"] != last
        ):
            raise Fault("LOG_GAP")
        last = seen[k] = h
    if not seen:
        raise Fault("LOG_EMPTY")
    return {
        "schema": "lab.guard-prefix/v1",
        "unique": len(seen),
        "native_schema": "FAIL" if mismatch else "PASS",
        "source_pattern_errors": mismatch,
        "chain": "CONTIGUOUS_FROM_ONE",
        "diagnostic_only": diagnostic,
        "duplicates": duplicates,
        "event_hash": last,
        "source_freshness": "UNKNOWN",
        "verified": False,
        "execution_authority": False,
    }
