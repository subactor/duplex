"""One local SQLite owner, stable offsets and continuity checks. No external actions."""

import sqlite3

from pydantic import Field

from .contract import ID, Fault, Hex, Strict, digest, encode, parse


class Reader(Strict):
    consumer_id: ID
    conversation_id: ID


class Commit(Reader):
    seq: int = Field(ge=1, le=2**63 - 1)
    event_hash: Hex


ZERO = "0" * 64


def open_db(path):
    db = sqlite3.connect(path, timeout=0.1)
    try:
        db.execute("PRAGMA locking_mode=EXCLUSIVE")
        db.execute("BEGIN EXCLUSIVE")
        names = {
            r[0]
            for r in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        }
        ver = db.execute("PRAGMA user_version").fetchone()[0]
        if names and (
            ver != 3
            or not {"event", "inbox", "result", "outbox", "tip", "binding", "cursors"} <= names
        ):
            raise Fault("LEGACY_OR_UNKNOWN_DATABASE")
        db.commit()
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA synchronous=FULL")
        db.executescript("""
        BEGIN EXCLUSIVE;
        CREATE TABLE IF NOT EXISTS event(cid TEXT,seq INTEGER,mid TEXT,fp TEXT,body TEXT,queued INTEGER,PRIMARY KEY(cid,seq),UNIQUE(cid,mid));
        CREATE TABLE IF NOT EXISTS inbox(n INTEGER PRIMARY KEY AUTOINCREMENT,cid TEXT,mid TEXT,phase TEXT,UNIQUE(cid,mid));
        CREATE TABLE IF NOT EXISTS result(cid TEXT,mid TEXT,answer TEXT,PRIMARY KEY(cid,mid),UNIQUE(cid,answer));
        CREATE TABLE IF NOT EXISTS outbox(id INTEGER PRIMARY KEY AUTOINCREMENT,body TEXT,tag TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS binding(name TEXT PRIMARY KEY,value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS tip(cid TEXT PRIMARY KEY,seq INTEGER,hash TEXT);
        CREATE TABLE IF NOT EXISTS cursors(consumer TEXT,cid TEXT,seq INTEGER,hash TEXT,PRIMARY KEY(consumer,cid));
        PRAGMA user_version=3;
        COMMIT;""")
        verify(db)
        return db
    except sqlite3.Error as e:
        db.close()
        if "locked" in str(e) or "busy" in str(e):
            raise Fault("DATABASE_BUSY") from None
        raise Fault("STORE_UNREADABLE") from e
    except BaseException:
        db.close()
        raise


def seal(db, event, fp):
    cid = event["conversation_id"]
    prev = db.execute("SELECT seq,hash FROM tip WHERE cid=?", (cid,)).fetchone() or (0, ZERO)
    if event["seq"] != prev[0] + 1:
        raise Fault("HISTORY_GAP")
    event["previous_hash"] = prev[1]
    event["event_hash"] = digest(encode([event, fp]))
    db.execute(
        "INSERT OR REPLACE INTO tip VALUES (?,?,?)", (cid, event["seq"], event["event_hash"])
    )


def checked(body, fp):
    e = parse(body)
    tag = e.pop("event_hash", None)
    if tag != digest(encode([e, fp])):
        raise Fault("HISTORY_DRIFT")
    e["event_hash"] = tag
    return e


def verify(db):
    if db.execute("PRAGMA quick_check").fetchone() != ("ok",):
        raise Fault("STORE_UNREADABLE")
    tips = {}
    for c, n, m, fp, body in db.execute("SELECT cid,seq,mid,fp,body FROM event ORDER BY cid,seq"):
        e = checked(body, fp)
        prev, h = tips.get(c, (0, ZERO))
        if (
            n != prev + 1
            or (e["conversation_id"], e["seq"], e["message_id"], e["previous_hash"]) != (c, n, m, h)
            or e.get("execution_authority") is not False
            or e.get("verified") is not False
        ):
            raise Fault("HISTORY_GAP")
        tips[c] = (n, e["event_hash"])
    if tips != {c: (n, h) for c, n, h in db.execute("SELECT * FROM tip")}:
        raise Fault("TIP_DRIFT")
    if tips and not db.execute("SELECT 1 FROM binding WHERE name='profile'").fetchone():
        raise Fault("CONFIG_MISSING")
    for cid, mid, phase in db.execute("SELECT cid,mid,phase FROM inbox"):
        if phase not in ("new", "running"):
            raise Fault("BAD_PHASE")
        row = db.execute("SELECT body FROM event WHERE cid=? AND mid=?", (cid, mid)).fetchone()
        if not row or parse(row[0])["type"] != "input":
            raise Fault("INBOX_ORPHAN")
    for cid, mid, answer in db.execute("SELECT * FROM result"):
        pair = db.execute(
            "SELECT a.body,b.body FROM event a JOIN event b ON a.cid=b.cid WHERE a.cid=? AND a.mid=? AND b.mid=?",
            (cid, mid, answer),
        ).fetchone()
        if not pair:
            raise Fault("RESULT_ORPHAN")
        a, b = map(parse, pair)
        if (
            a["type"] != "input"
            or b["type"] not in ("error", "advice")
            or b["reply_to"] != mid
            or b["seq"] <= a["seq"]
            or b["source_digest"] != a["source"]["digest"]
        ):
            raise Fault("RESULT_MISMATCH")
    if db.execute("""SELECT 1 FROM event e LEFT JOIN inbox i ON e.cid=i.cid AND e.mid=i.mid
     LEFT JOIN result r ON e.cid=r.cid AND e.mid=r.mid
     WHERE e.fp<>'' AND ((i.mid IS NULL)=(r.mid IS NULL)) LIMIT 1""").fetchone():
        raise Fault("RECEIPT_GAP")
    if db.execute("""SELECT 1 FROM event e LEFT JOIN result r ON e.cid=r.cid AND e.mid=r.answer
     WHERE e.fp='' AND r.answer IS NULL LIMIT 1""").fetchone():
        raise Fault("RESULT_ORPHAN")
    for c, n, h in db.execute("SELECT cid,seq,hash FROM cursors"):
        row = db.execute("SELECT body FROM event WHERE cid=? AND seq=?", (c, n)).fetchone()
        if not row or parse(row[0])["event_hash"] != h:
            raise Fault("CURSOR_DRIFT")
    for body, tag in db.execute("SELECT body,tag FROM outbox"):
        if tag != digest(body):
            raise Fault("OUTBOX_DRIFT")
    return len(tips)


def bind(db, key, value):
    raw = encode(value)
    with db:
        row = db.execute("SELECT value FROM binding WHERE name=?", (key,)).fetchone()
        if row and raw != row[0]:
            raise Fault("CONFIG_DRIFT")
        db.execute("INSERT OR IGNORE INTO binding VALUES (?,?)", (key, raw))


def read_cursor(db, consumer_id, conversation_id):
    r = Reader(consumer_id=consumer_id, conversation_id=conversation_id)
    row = db.execute(
        "SELECT seq,hash FROM cursors WHERE consumer=? AND cid=?",
        (r.consumer_id, r.conversation_id),
    ).fetchone()
    n, h = row or (0, ZERO)
    return dict(consumer_id=consumer_id, conversation_id=conversation_id, after=n, event_hash=h)


def commit(db, data):
    r = Commit.model_validate(data)
    c = r.conversation_id
    with db:
        pos = read_cursor(db, r.consumer_id, c)
        if r.seq > pos["after"] + 1:
            raise Fault("CURSOR_GAP")
        row = db.execute("SELECT body,fp FROM event WHERE cid=? AND seq=?", (c, r.seq)).fetchone()
        if not row or checked(*row)["event_hash"] != r.event_hash:
            raise Fault("CURSOR_MISMATCH")
        if r.seq <= pos["after"]:
            return dict(pos, duplicate=True)
        if parse(row[0])["previous_hash"] != pos["event_hash"]:
            raise Fault("CURSOR_DRIFT")
        db.execute(
            "INSERT OR REPLACE INTO cursors VALUES (?,?,?,?)",
            (r.consumer_id, c, r.seq, r.event_hash),
        )
    return dict(read_cursor(db, r.consumer_id, c), duplicate=False)


def enqueue(db, body):
    db.execute("INSERT INTO outbox(body,tag) VALUES (?,?)", (body, digest(body)))
