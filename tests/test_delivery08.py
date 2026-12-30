from pathlib import Path
import json
import pytest
from tools.verify08 import verify


def test_manifest_before_changes():
    root=Path(__file__).resolve().parents[1]
    manifest=json.loads((root/"MANIFEST.json").read_bytes())
    # Check only fixed fixtures. Developers can edit source without rebuilding the package.
    path="studio/pl-40000.md"
    one=dict(manifest,files={path:manifest["files"][path]})
    assert verify(one,lambda p:(root/p).read_bytes())==1
    with pytest.raises(ValueError,match="DRIFT"):
        verify(one,lambda p:b"bad")
