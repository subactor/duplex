"""Read selected source files as data. No imports from the inspected checkout."""

import argparse
import hashlib
import json
from pathlib import Path

INDEX = Path(__file__).resolve().parents[1] / "atlas/subactor-map.json"
LIMIT = 2 * 1024 * 1024


def check(root, row):
    rel = Path(row["path"])
    result = {"path": row["path"], "gap": row["gap"], "symbol": row["symbol"], "qualified": False}
    if not rel.parts or rel.is_absolute() or ".." in rel.parts:
        return dict(result, status="INVALID_PATH")
    try:
        path = root
        for part in rel.parts:
            path = path / part
            if path.is_symlink() or not path.resolve().is_relative_to(root):
                return dict(result, status="UNSAFE_PATH")
        if not path.is_file():
            return dict(result, status="MISSING")
        with path.open("rb") as f:
            data = f.read(LIMIT + 1)
        if len(data) > LIMIT:
            return dict(result, status="TOO_LARGE")
        txt = data.decode("utf-8")
    except (RuntimeError, ValueError, OSError):
        return dict(result, status="UNREADABLE")
    state = (
        "FILE_ONLY"
        if not row["symbol"]
        else ("SYMBOL_TEXT" if row["symbol"] in txt else "SYMBOL_MISSING")
    )
    return dict(
        result,
        status=state,
        sha256=hashlib.sha256(data).hexdigest(),
        lines=len(txt.splitlines()),
        index_lines=row["lines"],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--dockuri", action="store_true")
    opt = parser.parse_args()
    if not opt.root.is_dir() or opt.root.is_symlink():
        parser.error("Use a real directory containing an offline checkout")
    root = opt.root.resolve(strict=True)
    index = json.loads(
        (INDEX.with_name("dockuri-map.json") if opt.dockuri else INDEX).read_text(encoding="utf-8")
    )
    print(
        json.dumps(
            {
                "index_sha256": index["sha256"],
                "scope": "text only",
                "files": [check(root, r) for r in index["matches"]],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
