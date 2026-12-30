"""Transactional, content-addressed draft archive. No action queue."""

import sqlite3
from pathlib import Path

from duplex.contract import Fault, encode, parse, wire

from .flow import Build, preview


class Archive:
    def __init__(self, path):
        p = Path(path).absolute()
        if str(path) != ":memory:" and (p.resolve() != p or p.is_symlink()):
            raise Fault("ARCHIVE_PATH")
        self.db = sqlite3.connect(path)
        try:
            self.db.execute("PRAGMA trusted_schema=OFF")
            app = self.db.execute("PRAGMA application_id").fetchone()[0]
            if app not in (0, 50501) or (
                not app and self.db.execute("SELECT 1 FROM sqlite_master").fetchone()
            ):
                raise Fault("FOREIGN_ARCHIVE")
            self.db.executescript("""BEGIN; PRAGMA application_id=50501;
            CREATE TABLE IF NOT EXISTS portfolio(urn TEXT PRIMARY KEY,revision TEXT NOT NULL,request TEXT NOT NULL,body TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS piece(urn TEXT,portfolio TEXT,name TEXT,PRIMARY KEY(urn,portfolio));
            COMMIT;""")
        except BaseException:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def save(self, reg, req):
        b = preview(reg, req)
        u = b["urn"]
        with self.db:
            if not self.db.execute("SELECT 1 FROM portfolio WHERE urn=?", (u,)).fetchone():
                self.db.execute(
                    "INSERT INTO portfolio VALUES(?,?,?,?)",
                    (u, reg.revision, encode(wire(req)), encode(b)),
                )
                self.db.executemany(
                    "INSERT INTO piece VALUES(?,?,?)",
                    [(a["urn"], u, n) for n, a in b["artifacts"].items()],
                )
            if self.read(reg, u) != b:
                raise Fault("ARCHIVE_DRIFT")
        return b

    def read(self, reg, u):
        name = None
        target = u
        if u.startswith("urn:example:duplex:draft:"):
            hit = self.db.execute(
                "SELECT portfolio,name FROM piece WHERE urn=? ORDER BY portfolio LIMIT 1", (u,)
            ).fetchone()
            if not hit:
                raise Fault("URN_NOT_FOUND")
            target, name = hit
        row = self.db.execute(
            "SELECT request,body FROM portfolio WHERE urn=?", (target,)
        ).fetchone()
        if not row:
            raise Fault("URN_NOT_FOUND")
        b = preview(reg, Build.model_validate(parse(row[0])))
        parts = set(self.db.execute("SELECT name,urn FROM piece WHERE portfolio=?", (target,)))
        if (
            parts != {(k, x["urn"]) for k, x in b["artifacts"].items()}
            or b["urn"] != target
            or row[1] != encode(b)
        ):
            raise Fault("ARCHIVE_DRIFT")
        if name is None:
            return b
        if b["artifacts"][name]["urn"] != u:
            raise Fault("ARCHIVE_DRIFT")
        return b["artifacts"][name]

    def recent(self, reg):
        reg.verify()
        return [
            r[0]
            for r in self.db.execute(
                "SELECT urn FROM portfolio WHERE revision=? ORDER BY rowid DESC LIMIT 20",
                (reg.revision,),
            )
        ]
