"""Generate static evidence views in a new directory. No sockets or model."""

import argparse
import asyncio
import contextlib
import json
import tempfile
from pathlib import Path

from duplex.artifacts import Vault
from duplex.core import Hub
from duplex.d1 import agent_state, observe, packet
from duplex.proof import anchor
from duplex.registry import Catalog

ROOT = Path(__file__).resolve().parents[1]
PIN = "sha256:3ea2f6b0735a1057a609eac34fee42c5ab5809290db18f714331fbf30df2c2b5"


def source(root):
    p = root / "projection/generated/views.json"
    return Catalog(
        p,
        Path(str(p) + ".meta.json"),
        root / "projection/views.registry.policy",
        expected_pin=PIN,
        root=root,
    )


def save(dir, name, value):
    (dir / (name + ".json")).write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


async def demo(dest):
    dest.mkdir(parents=True, exist_ok=False)
    cat = source(ROOT / "samples/faktury")
    ask = json.loads((ROOT / "examples/lookup.json").read_bytes())
    ask.update(
        registry_id=cat.id,
        registry_revision=cat.revision,
        conversation_id="atlas-view",
        message_id="view-1",
        document={
            "schema": "lab.registry-lookup/v1",
            "case_id": "atlas",
            "entry_id": sorted(cat.views)[0],
        },
    )
    save(dest, "view-request", ask)
    with tempfile.TemporaryDirectory() as d:
        db = Path(d) / "history.db"
        assets = Path(d) / "views.db"
        with (
            contextlib.closing(Hub(db, catalog=cat)) as hub,
            contextlib.closing(Vault(assets)) as vault,
        ):
            async with hub.running():
                hub.submit(ask)
                row = await hub.wait("atlas-view", "view-1", 3)
            m = vault.save(hub, "atlas-view", row["seq"])
            u = m["urn"]
            save(dest, "anchor", anchor(hub))
            save(dest, "manifest", m)
        with (
            contextlib.closing(Hub(db, catalog=cat)) as hub,
            contextlib.closing(Vault(assets)) as vault,
        ):
            for fmt, urn in m["views"][u]["representations"].items():
                media, content = vault.resolve(hub, urn)
                (dest / ("view." + fmt)).write_bytes(content)
    with contextlib.closing(Hub()) as hub:
        ask = json.loads((ROOT / "examples/d1-request.json").read_bytes())
        hub.submit(ask)
        p = packet(hub, "c-01", "m1")
        a = {
            "schema": "lab.d1-answer/v1",
            "model": "d1:2b",
            "request_sha256": p["request_sha256"],
            "choice": "E01",
            "probabilities": {
                "E01": 0.8,
                "E02": 0.14,
                "NO_MATCH": 0.02,
                "CLARIFY": 0.02,
                "DEFER_TO_OWNER": 0.02,
            },
            "confidence": 0.8,
        }
        save(dest, "d1-packet", p)
        save(dest, "d1-answer-synthetic", a)
        save(dest, "d1-observation", observe(hub, "c-01", "m1", a))
    save(
        dest,
        "agents",
        [
            agent_state("doctor", {"status": "blocked", "summary": {"high": 2}}),
            agent_state("guard", {"observations": [{"kind": "stale"}]}),
        ],
    )
    return u


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("output", type=Path)
    print(asyncio.run(demo(p.parse_args().output)))
