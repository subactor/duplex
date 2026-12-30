"""Verify the exact r6.82 delta or full archive. Print DSL candidates, never extract or run."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def scan(path):
    expected = json.loads((BASE / "atlas/BASIS.json").read_bytes())["sha256"]
    with path.open("rb") as f:
        pin = hashlib.file_digest(f, "sha256").hexdigest()
    if pin not in (expected, "c9c70d2f1f4d14989c5e11832f3fda260562523b3613fb47c0c3d844caef1fc9"):
        raise ValueError(
            "Expected Atlas r6.82-095004Z full or delta. A different baseline needs its own review."
        )
    locked = json.loads((BASE / "duplex/projects.json").read_bytes())
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        records = []
        for p in locked:
            root = "development/github.com/" + p["repo"] + "/"
            for file, key in [
                ("ATLAS-OPEN-BACKLOG.json", "backlog_sha256"),
                ("URIBUS-INTEGRATION-REVIEW.json", "review_sha256"),
            ]:
                if sha(z.read(root + "docs/planfile/" + file)) != p[key]:
                    raise ValueError(p["repo"])
            items = []
            for n in names:
                if n.startswith(root) and n.endswith(
                    (".schema.json", ".gbnf", ".ebnf", ".proto", ".policy", ".dsl", ".oql")
                ):
                    if any(
                        x.startswith(".") or x.lower() in ("private", "secrets", "credentials")
                        for x in n.split("/")
                    ):
                        continue
                    items.append({"path": n, "sha256": sha(z.read(n))})
            records.append({"repo": p["repo"], "dsl_candidates": items})
    return dict(
        sha256=pin,
        kind="delta" if pin == expected else "full",
        verified_pairs=len(records),
        projects=records,
    )


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("archive", type=Path)
    print(json.dumps(scan(a.parse_args().archive), indent=2))
