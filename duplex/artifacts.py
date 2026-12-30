"""Static, advisory-only URN views. No URI process resolution, external URLs or script."""

import re
import sqlite3
from datetime import datetime
from html import escape
from pathlib import Path

from .contract import Fault, encode, parse
from .ledger import verify
from .native_graph import evaluate
from .native_journal import Journal, canonical, digest, sha256, verify_chain

TYPES = {"json": "application/json", "html": "text/html", "svg": "image/svg+xml"}
CSP = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
PREFIX = "urn:example:dockuri:"
PATTERN = re.compile(
    r"urn:example:dockuri:(?:view|asset):duplex:[0-9a-f]{64}(?::(?:html|svg|json))?:v1"
)


def assessment(row, cat):
    graph = {
        "graph_id": "duplex.readonly",
        "revision": row["event_hash"],
        "nodes": [
            {"id": "history", "label": "Historia", "depends_on": [], "evidence_keys": ["chain"]},
            {
                "id": "registry",
                "label": "Registry",
                "depends_on": ["history"],
                "evidence_keys": ["pin"],
            },
            {
                "id": "outcome",
                "label": "Odbiór",
                "depends_on": ["registry"],
                "evidence_keys": ["independent_review"],
            },
        ],
    }
    return evaluate(
        graph,
        {
            "graph_id": graph["graph_id"],
            "revision": graph["revision"],
            "snapshot_id": row["message_id"],
            "evidence": {
                "chain": "PASS",
                "pin": "PASS" if cat == "PIN_MATCH" else "UNKNOWN",
                "independent_review": "UNKNOWN",
            },
        },
    )


def render(data):
    q = escape
    values = [
        ("Projekt", data["project"]),
        ("Rozmowa", data["conversation_id"]),
        ("Registry", data["registry_id"]),
        ("Rewizja", data["registry_revision"]),
        ("Kontrola katalogu", data["catalog"]),
        ("Odbiór niezależny", "UNKNOWN"),
    ]
    for origin in data["referenced_views"]:
        values.extend(
            [
                ("Widok z Registry", origin["uri"]),
                ("Rewizja widoku", origin["revision"]),
                ("Deklarowany SHA-256 SVGDoc", origin["sha256"]),
            ]
        )
    desc = "".join(f"<dt>{q(a)}</dt><dd>{q(b)}</dd>" for a, b in values)
    seq = str(data["seq"])
    page = f"""<!doctype html><html lang="pl"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';base-uri 'none';form-action 'none'">
<title>Registry · zdarzenie {seq}</title>
<style>body{{font:16px/1.5 system-ui;color:#172d39;background:#f0f3f2;margin:0;padding:5vw}}main{{max-width:740px;background:white;margin:auto;border-top:6px solid #086d64;padding:clamp(20px,5vw,54px);box-shadow:0 12px 40px #19313e10}}header,footer{{color:#22655e;font-weight:650;letter-spacing:.08em;font-size:13px}}h1{{font-size:clamp(1.3rem,4vw,2.1rem);margin-bottom:0}}dl{{display:grid;grid-template-columns: minmax(100px,35%) 1fr;border-top:1px solid #d6dfdd;margin-block:30px}}dd,dt{{margin:0;padding:11px 0;border-bottom:1px solid #d6dfdd}}dd,code{{font:14px/1.6 monospace;overflow-wrap:anywhere;min-width:0}}dt{{color:#55646d}}p,code{{overflow-wrap:anywhere}}section{{padding:14px;background:#edf6f2}}footer{{margin-top:22px}}</style>
<main><header>REGISTRY DUPLEX &nbsp; / &nbsp; ZDARZENIE {seq}</header><h1>{q(data["classification"])}</h1>
<p>{q(data["reason"])}</p><dl>{desc}</dl><section>Skrót zdarzenia<br><code>{data["event_hash"]}</code></section><footer>TYLKO DO ODCZYTU · BRAK ZGODY WYKONAWCZEJ</footer></main></html>"""
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="360" viewBox="0 0 860 360" role="img" aria-labelledby="title">
<title id="title">Wynik obserwacji • {q(data["classification"])}</title><rect width="860" height="360" fill="#f3f6f5"/><rect width="10" height="360" fill="#0c7767"/>
<g font-family="sans-serif" fill="#173340"><text x="42" y="52" font-size="16" letter-spacing="2">REGISTRY DUPLEX  /  ZDARZENIE {seq}</text>
<text x="42" y="117" font-weight="bold" font-size="36">{q(data["classification"][:31])}</text>
<text x="42" y="155" font-size="20">{q(data["reason"][:51])}</text>
<path d="M42 183H815" stroke="#a2c6be"/>
<text x="42" y="222" font-size="18">{q(data["project"][:46])}  ·  {q(data["catalog"])}</text>
<text x="42" y="258" font-family="monospace" font-size="15">{data["event_hash"]}</text>
<text x="42" y="319" fill="#086d64" font-size="17">Odbiór UNKNOWN  ·  Widok bez uprawnień wykonawczych</text></g></svg>"""
    return {"json": canonical(data), "html": page.encode(), "svg": svg.encode()}


def build(hub, cid, seq):
    verify(hub.db)
    rows = hub.history(cid, seq - 1, 1)
    if not rows or rows[0]["type"] not in ("advice", "error"):
        raise Fault("RESULT_REQUIRED")
    ev = rows[0]
    catalog = "UNBOUND"
    if hub.catalog:
        hub.catalog.verify(ev)
        catalog = hub.catalog.status()
        if catalog != "PIN_MATCH":
            raise Fault("VIEW_PIN_REQUIRED")
    doc = ev.get("document", {})
    data = {
        k: ev[k]
        for k in (
            "project",
            "registry_id",
            "registry_revision",
            "conversation_id",
            "seq",
            "message_id",
            "event_hash",
            "source_digest",
            "reply_to",
            "at",
        )
    }
    data.update(
        schema="lab.observation-view/v1",
        catalog=catalog,
        pin=getattr(hub.catalog, "pin", None),
        referenced_views=[
            hub.catalog.views[r["entry_id"]]
            for r in doc.get("matches", [])
            if hub.catalog and r["entry_id"] in hub.catalog.views
        ],
        classification=doc.get("classification", "ERROR"),
        reason=ev.get("code") or doc.get("reason", "CATALOG_LOOKUP"),
        assessment=assessment(ev, catalog),
        execution_authority=False,
        verified=False,
    )
    payload = render(data)
    # Exact output bytes, source and renderer revision identify this immutable view.
    hashes = {k: sha256(v) for k, v in payload.items()}
    key = digest({"renderer": "duplex.static/1", "event": ev["event_hash"], "hashes": hashes})
    urn = PREFIX + "view:duplex:" + key + ":v1"
    reps = {k: PREFIX + "asset:duplex:" + key + ":" + k + ":v1" for k in payload}
    artifacts = {
        reps[k]: dict(
            sha256=hashes[k],
            mediaType=TYPES[k],
            version="1.0.0",
            executionAuthority=False,
            kind="presentation-data",
        )
        for k in payload
    }
    j = Journal(key)
    for k in sorted(reps):
        j.append(
            "projection",
            "STORED_VIEW",
            reps[k],
            timestamp=int(datetime.fromisoformat(ev["at"]).timestamp()),
        )
    manifest = {
        "schema": "lab.urn-registry/v1",
        "executionAuthority": False,
        "urn": urn,
        "views": {
            urn: {
                "input": "lab.observation-view/v1",
                "presentation": "summary-card",
                "representations": reps,
            }
        },
        "artifacts": artifacts,
        "journal": j.events,
    }
    if not verify_chain(j.events):
        raise Fault("JOURNAL_DRIFT")
    return manifest, payload


class Vault:
    """One local file dedicated to derived representations. Recoverable from primary records."""

    def __init__(self, path):
        p = Path(path).absolute()
        if str(path) != ":memory:" and (p.is_symlink() or p.resolve() != p):
            raise Fault("VIEW_PATH")
        self.db = sqlite3.connect(path)
        try:
            self.db.execute("PRAGMA trusted_schema=OFF")
            app = self.db.execute("PRAGMA application_id").fetchone()[0]
            if app not in (0, 40821) or (
                not app and self.db.execute("SELECT 1 FROM sqlite_master").fetchone()
            ):
                raise Fault("FOREIGN_VAULT")
            self.db.executescript("""BEGIN; PRAGMA application_id=40821;
            CREATE TABLE IF NOT EXISTS views(urn TEXT PRIMARY KEY, cid TEXT, seq INTEGER, manifest TEXT);
            CREATE TABLE IF NOT EXISTS blobs(urn TEXT PRIMARY KEY, view TEXT, fmt TEXT, body BLOB, UNIQUE(view,fmt));
            COMMIT;""")
        except BaseException:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def save(self, hub, cid, seq):
        m, objects = build(hub, cid, seq)
        u = m["urn"]
        with self.db:
            if not self.db.execute("SELECT 1 FROM views WHERE urn=?", (u,)).fetchone():
                self.db.execute("INSERT INTO views VALUES(?,?,?,?)", (u, cid, seq, encode(m)))
                for fmt, key in m["views"][u]["representations"].items():
                    self.db.execute(
                        "INSERT INTO blobs VALUES (?,?,?,?)", (key, u, fmt, objects[fmt])
                    )
            self.resolve(hub, u)
        return m

    def resolve(self, hub, urn):
        if not PATTERN.fullmatch(urn):
            raise Fault("INVALID_URN")
        key = urn.split(":")[5]
        view = PREFIX + "view:duplex:" + key + ":v1"
        hit = self.db.execute("SELECT cid,seq,manifest FROM views WHERE urn=?", (view,)).fetchone()
        if not hit:
            raise Fault("URN_NOT_FOUND")
        cid, seq, stored = hit
        m, expected = build(hub, cid, seq)
        if m["urn"] != view or stored != encode(m) or not verify_chain(parse(stored)["journal"]):
            raise Fault("VIEW_DRIFT")
        parts = {
            a: (b, c)
            for a, b, c in self.db.execute("SELECT urn,fmt,body FROM blobs WHERE view=?", (view,))
        }
        reps = m["views"][view]["representations"]
        if parts != {k: (fmt, expected[fmt]) for fmt, k in reps.items()}:
            raise Fault("ARTIFACT_DRIFT")
        if urn == view:
            return "application/json", stored.encode()
        if urn not in parts:
            raise Fault("URN_NOT_FOUND")
        fmt, body = parts[urn]
        return TYPES[fmt], body
