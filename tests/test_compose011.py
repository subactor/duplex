"""Check report logic and incomplete-run rejection. Does not launch services."""
import json
from pathlib import Path
import socket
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


def test_check_port_in_use():
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1",0))
        s.listen(1)
        busy=s.getsockname()[1]
        with pytest.raises(RuntimeError,match="already in use"):
            cli.check_port(busy)


def test_suite_alt_ports(monkeypatch):
    monkeypatch.setattr(cli.shutil,"which",lambda name:"docker")
    expected={"test":"duplex09","cursor":2,"tip":"f"*64}
    native={"test":"duplex011-asr","source":"synthetic-pl","wer":.2}
    stats={"stt":{"n":12},"ocr":{"n":3},"acks":24}
    browser=[json.dumps(expected),"PASS MEDIA011","PASS desktop integration",
             "DUPLEX_METRICS "+json.dumps(stats)]
    overrides=[]
    endpoints=[]

    def simulate(args,**kwargs):
        if "-f" in args:
            last_f=args[len(args)-1-args[::-1].index("-f")+1]
            if last_f.endswith(".yaml") and Path(last_f).exists() and "!override" in Path(last_f).read_text(encoding="utf-8"):
                overrides.append(Path(last_f).read_text(encoding="utf-8"))
        if "studio.score011" in args:
            return json.dumps(native)
        if "--exit-code-from" in args:
            return "\n".join(browser)
        return ""
    monkeypatch.setattr(cli,"run",simulate)
    monkeypatch.setattr(cli,"verify_volume",lambda exp,endpoint=None:endpoints.append(endpoint))
    report={}
    cli.suite(report,studio_port=18945,vnc_port=16980)
    assert report["volume_readback"]=="PASS"
    assert overrides and "127.0.0.1:18945:8045" in overrides[0] and "127.0.0.1:16980:6080" in overrides[0]
    assert all("subactor-duplex" not in o for o in overrides), "a check must not retag lab images"
    assert f"image: {cli.PROJECT}-media:local" in overrides[0] and f"image: {cli.PROJECT}-desktop:local" in overrides[0]
    assert endpoints==["http://127.0.0.1:18945/studio/live/events"]
