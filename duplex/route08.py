"""Pure resource recommendation over trusted local snapshots. No client or execution API."""
from typing import Annotated, Literal

from pydantic import Field

from .contract import Strict, ID, Hex, digest, encode, parse, wire

Count = Annotated[int, Field(ge=0, le=10**9)]
Role = Literal["draft", "rank", "stt", "tts", "ar"]


class Candidate(Strict):
    id: ID
    role: Role
    location: Literal["local", "api.oqllm.com"]
    ram_mib: Count
    vram_mib: Count
    p95_ms: Count
    cost_micro: Count
    evaluated: bool
    available: bool


class Snapshot(Strict):
    schema_: Literal["subactor.duplex/budget/v1"] = Field(alias="schema")
    registry_revision: Hex
    case: ID
    age_ms: Count
    ttl_ms: Count
    role: Role
    ram_mib: Count
    vram_mib: Count
    budget_micro: Count
    remote_permitted: bool
    public_slice: bool
    candidates: list[Candidate] = Field(max_length=32)


def suggest(raw, current_revision):
    obj = Snapshot.model_validate(parse(raw))
    result = dict(schema="subactor.duplex/suggestion/v1", request=digest(encode(wire(obj))),
                  case=obj.case, role=obj.role, verified=False, execution_authority=False)
    if current_revision != obj.registry_revision or obj.age_ms > 5000 or obj.ttl_ms == 0:
        return dict(result, state="STALE")
    if len({c.id for c in obj.candidates}) != len(obj.candidates):
        return dict(result, state="CONFLICT")
    viable = []
    for c in obj.candidates:
        if c.role != obj.role or not c.available or not c.evaluated:
            continue
        if not 0 < c.p95_ms <= obj.ttl_ms or c.cost_micro > obj.budget_micro:
            continue
        if c.ram_mib > obj.ram_mib or c.vram_mib > obj.vram_mib:
            continue
        if c.location != "local" and not (
            obj.remote_permitted and obj.public_slice and obj.role != "ar"
        ):
            continue
        viable.append(c)
    if not viable:
        return dict(result, state={"tts":"CAPTIONS","stt":"TYPE","ar":"HIDE"}.get(obj.role,"ASK"))
    pick=min(viable,key=lambda c:(c.location!="local",c.cost_micro,c.p95_ms,c.id))
    return dict(result,state="REVIEW_ONLY",candidate=pick.id)


if __name__ == "__main__":
    import sys
    from studio.registry import Registry
    reg=Registry()
    reg.verify()
    print(encode(suggest(sys.stdin.buffer.read(262145),reg.revision)))
