import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture()
def frame():
    return json.loads((ROOT / "examples/request.json").read_text(encoding="utf-8"))
