import json
from pathlib import Path
import pytest
from duplex.contract import encode
from duplex.route08 import suggest
from studio.registry import Registry


def cases(d):
    def go(**change):
        r=suggest(encode(dict(d,**change)), d["registry_revision"])
        assert r["verified"] is r["execution_authority"] is False
        return r.get("candidate",r["state"])
    assert go()=="lean"
    assert go(ram_mib=1000)=="ASK"
    allow=dict(ram_mib=1000,remote_permitted=True,public_slice=True)
    assert go(**allow)=="remote"
    assert go(**allow,budget_micro=3)=="ASK"
    assert go(**allow,ttl_ms=410)=="ASK"
    assert go(**allow,candidates=[dict(c,evaluated=False) for c in d["candidates"]])=="ASK"
    assert go(**allow,age_ms=5001)=="STALE"
    assert go(registry_revision="a"*64)=="STALE"
    assert go(role="tts")=="CAPTIONS"
    assert go(role="stt")=="TYPE"
    assert go(role="ar")=="HIDE"
    assert go(candidates=2*d["candidates"])=="CONFLICT"
    assert go(candidates=[dict(c,vram_mib=1) for c in d["candidates"]])=="ASK"
    for extra in [dict(execution_authority=True),dict(ttl_ms=True),dict(remote_permitted="yes")]:
        with pytest.raises(ValueError):
            go(**extra)


def test_candidates():
    sample=json.loads((Path(__file__).resolve().parents[1]/"examples/budget08.json").read_bytes())
    assert sample["registry_revision"]==Registry().revision
    cases(sample)
