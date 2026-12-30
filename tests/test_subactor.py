import json

import pytest

from tools.check_subactor import INDEX, check


def test_index_probe_is_text_only(tmp_path):
    root = tmp_path.resolve()
    rows = json.loads(INDEX.read_text(encoding="utf-8"))["matches"]
    assert len({r["path"] for r in rows}) == 15
    assert {check(root, r)["status"] for r in rows} == {"MISSING"}
    row = rows[0]
    p = root / row["path"]
    p.parent.mkdir(parents=True)
    p.write_text("raise AssertionError() # " + row["symbol"], encoding="utf-8")
    assert check(root, row)["status"] == "SYMBOL_TEXT"
    assert not check(root, row)["qualified"]
    assert check(root, dict(row, path="../text"))["status"] == "INVALID_PATH"
    assert check(root, dict(row, symbol="other"))["status"] == "SYMBOL_MISSING"
    assert check(root, dict(row, symbol=""))["status"] == "FILE_ONLY"


def test_index_symlink(tmp_path):
    root = tmp_path.resolve()
    row = json.loads(INDEX.read_text(encoding="utf-8"))["matches"][0]
    p = root / row["path"]
    p.parent.mkdir(parents=True)
    try:
        p.symlink_to(INDEX)
    except OSError:
        pytest.skip("symlinks are unavailable")
    assert check(root, row)["status"] == "UNSAFE_PATH"
