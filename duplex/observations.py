"""Pure projection of historical check observations, not a webhook listener."""

from datetime import datetime
from typing import Literal

from pydantic import Field, model_validator

from .contract import ID, Fault, Strict


class Observation(Strict):
    event_id: ID
    project: str
    check: ID
    revision: ID
    attempt: int = Field(ge=1)
    source_time: datetime
    observed_at: datetime
    status: Literal["PASS", "FAIL", "UNKNOWN"]

    @model_validator(mode="after")
    def clocks(self):
        if (
            not self.observed_at.tzinfo
            or not self.source_time.tzinfo
            or self.source_time > self.observed_at
        ):
            raise ValueError("Observation requires ordered aware timestamps")
        return self


def project(observations, *, project_id, check, expected_revision, now, ttl_seconds):
    """Pin current revision outside the log. Event arrival time is never revision order."""
    if ttl_seconds < 0 or now.tzinfo is None:
        raise ValueError("clock")
    seen = {}
    for e in observations:
        if e.observed_at > now:
            continue
        if e.event_id in seen and seen[e.event_id] != e:
            raise Fault("EVENT_ID_CONFLICT")
        seen[e.event_id] = e
    scope = [e for e in seen.values() if e.project == project_id and e.check == check]
    current = [e for e in scope if e.revision == expected_revision]
    ans = dict(
        revision=expected_revision,
        historical=sorted(e.event_id for e in scope if e.revision != expected_revision),
        status="UNKNOWN",
        freshness="MISSING",
        formal_acceptance=False,
        execution_authority=False,
    )
    if not current:
        return ans
    last = max(e.attempt for e in current)
    relevant = [e for e in current if e.attempt == last]
    age = max((now - e.source_time).total_seconds() for e in relevant)
    states = {e.status for e in relevant}
    ans.update(
        attempt=last,
        ids=sorted(e.event_id for e in relevant),
        age_s=age,
        freshness="STALE" if age > ttl_seconds else "FRESH",
    )
    if len(states) > 1:
        ans["status"] = "CONFLICT"
    elif age <= ttl_seconds:
        ans["status"] = next(iter(states))
    return ans
