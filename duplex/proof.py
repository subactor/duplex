"""Explicit offline anchor and observer continuity. No key management or grants."""

from typing import Literal

from pydantic import Field

from .contract import ID, Fault, Hex, Strict, digest, encode, wire
from .ledger import checked, verify


class Point(Strict):
    conversation_id: ID
    seq: int = Field(ge=1, le=2**63 - 1)
    event_hash: Hex


class Anchor(Strict):
    schema_: Literal["lab.history-anchor/v1"] = Field(alias="schema")
    profile_hash: Hex
    tips: list[Point]
    readers: dict[ID, list[Point]]


def profile(db):
    return digest(
        encode([list(t) for t in db.execute("SELECT name,value FROM binding ORDER BY name")])
    )


def point(c, n, h):
    return {"conversation_id": c, "seq": n, "event_hash": h}


def anchor(hub):
    verify(hub.db)
    readers = {}
    for user, c, n, h in hub.db.execute("SELECT * FROM cursors ORDER BY consumer,cid"):
        readers.setdefault(user, []).append(point(c, n, h))
    return {
        "schema": "lab.history-anchor/v1",
        "profile_hash": profile(hub.db),
        "tips": [point(*t) for t in hub.db.execute("SELECT * FROM tip ORDER BY cid")],
        "readers": readers,
    }


def require_anchor(hub, raw, expected):
    """expected is independently obtained SHA256 of encode(anchor), not of a pretty file."""
    a = Anchor.model_validate(raw)
    if digest(encode(wire(a))) != expected:
        raise Fault("ANCHOR_PIN")
    if profile(hub.db) != a.profile_hash:
        raise Fault("ANCHOR_PROFILE")
    verify(hub.db)
    if hub.catalog and hub.catalog.status() != "PIN_MATCH":
        raise Fault("ANCHOR_REGISTRY")
    for group in [a.tips, *a.readers.values()]:
        if len(group) != len({p.conversation_id for p in group}):
            raise Fault("ANCHOR_DUPLICATE")
        for p in group:
            row = hub.db.execute(
                "SELECT body,fp FROM event WHERE cid=? AND seq=?", (p.conversation_id, p.seq)
            ).fetchone()
            if not row or checked(*row)["event_hash"] != p.event_hash:
                raise Fault("HISTORY_ROLLBACK")
    for name, points in a.readers.items():
        for p in points:
            if hub.cursor(name, p.conversation_id)["after"] < p.seq:
                raise Fault("CURSOR_ROLLBACK")
    return "PREFIX_MATCH"
