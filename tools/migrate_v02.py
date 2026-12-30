"""Offline copy of completed v0.2 lab history into an unused, unbound v0.3 DB."""

import argparse
import hashlib
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from duplex.contract import Fault, parse
from duplex.core import Hub
from duplex.ledger import bind, verify


def hash_file(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def migrate(source, destination):
    src = Path(source).absolute()
    dest = Path(destination).absolute()
    if src.is_symlink() or not src.is_file() or dest.exists() or dest.is_symlink():
        raise Fault("COPY_PATH")
    if any(
        Path(str(p) + ext).exists() for p in (src, dest) for ext in ("-wal", "-shm", "-journal")
    ):
        raise Fault("CLOSED_COPY_REQUIRED")
    sha = hash_file(src)
    # Caller supplies a trusted, inactive file copy without a live WAL.
    with closing(sqlite3.connect(src.as_uri() + "?mode=ro&immutable=1", uri=True)) as old:
        old.execute("pragma trusted_schema=off")
        if old.execute("pragma user_version").fetchone() != (0,) or old.execute(
            "pragma quick_check"
        ).fetchone() != ("ok",):
            raise Fault("NOT_V02")
        if {
            r[0]
            for r in old.execute(
                "select name from sqlite_master where type='table' and name not like 'sqlite_%'"
            )
        } != {"inbox", "result", "event", "outbox"}:
            raise Fault("NOT_V02")
        if (
            old.execute("select 1 from inbox limit 1").fetchone()
            or old.execute("select 1 from outbox limit 1").fetchone()
        ):
            raise Fault("UNFINISHED_V02")
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            staged = Path(tmp) / "copy.db"
            with closing(Hub(staged)) as h:
                with h.db:
                    for cid, seq, mid, fp, body, queued in old.execute(
                        "select cid,seq,mid,fp,body,queued from event order by cid,seq"
                    ):
                        ev = parse(body)
                        if (
                            (cid, seq, mid) != (ev["conversation_id"], ev["seq"], ev["message_id"])
                            or ev["verified"] is not False
                            or ev["execution_authority"] is not False
                        ):
                            raise Fault("INVALID_ARCHIVE")
                        if (
                            seq != h.height(cid) + 1
                            or ev["type"] not in ("input", "advice", "error")
                            or "event_hash" in ev
                            or "previous_hash" in ev
                        ):
                            raise Fault("INVALID_ARCHIVE")
                        if ev.get("model") == "registry-lookup":
                            raise Fault("UNBOUND_MIGRATION_ONLY")
                        ev["legacy_source"] = "0.2.0"
                        original = ev["at"]
                        h.append(ev, fp, queued, original_time=original)
                    h.db.executemany(
                        "insert into result values(?,?,?)",
                        old.execute("select cid,mid,answer from result"),
                    )
                    conversations = verify(h.db)
                    count = h.db.execute("select count(*) from event").fetchone()[0]
                bind(h.db, "legacy_sha256", sha)
            if hash_file(src) != sha:
                raise Fault("COPY_CHANGED")
            os.link(staged, dest)
    return dict(conversations=conversations, events=count, legacy_sha256=sha, verified=False)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("source")
    a.add_argument("destination")
    args = a.parse_args()
    print(migrate(args.source, args.destination))
