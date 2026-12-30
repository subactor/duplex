"""Check report logic and incomplete-run rejection. Does not launch services."""
import json
import pytest
from tools import compose011 as cli


def test_reports(monkeypatch):
    received=[]
    monkeypatch.setattr(cli.shutil,"which",lambda name:"docker")
    expected={"test":"duplex09","cursor":2,"tip":"f"*64}
    native={"test":"duplex011-asr","source":"synthetic-pl","wer":.2}
    stats={"stt":{"n":12},"ocr":{"n":3},"acks":24}
    browser=[json.dumps(expected),"PASS MEDIA011","PASS desktop integration",
             "DUPLEX_METRICS "+json.dumps(stats)]

    def simulate(args,**kwargs):
        if "studio.score011" in args:
            return json.dumps(native)
        if "--exit-code-from" in args:
            return "\n".join(browser)
        return ""
    monkeypatch.setattr(cli,"run",simulate)
    monkeypatch.setattr(cli,"verify_volume",received.append)
    report={}
    cli.suite(report)
    assert received==[expected] and report["volume_readback"]=="PASS"
    assert report["browser"]==stats and report["synthetic_pl"]==native
    browser.pop()
    with pytest.raises(RuntimeError,match="Missing simultaneous metrics"):
        cli.suite({})
    native["wer"]=1.0
    with pytest.raises(RuntimeError,match="Missing native speech report"):
        cli.suite({})
