"""Explicit local verification of an isolated Compose project. No production config."""
import hashlib
import json
from pathlib import Path
import secrets
import subprocess
import time
from urllib.request import ProxyHandler, build_opener

ROOT=Path(__file__).resolve().parents[1]
PROJECT="duplex010-check-"+secrets.token_hex(4)
DOCKER=["docker","compose","-p",PROJECT]
LAB=DOCKER+["-f","compose.lab.yaml","-f","compose.media.yaml","-f","compose.verify.yaml"]
ENDPOINT="http://127.0.0.1:8045/studio/live/events"
LOCAL=build_opener(ProxyHandler({}))


def run(args, *, capture=False, timeout=1800):
    print("+"," ".join(args),flush=True)
    if not capture:
        subprocess.run(args,cwd=ROOT,timeout=timeout,check=True)
        return ""
    p=subprocess.run(args,cwd=ROOT,timeout=timeout,stdout=subprocess.PIPE,
                     stderr=subprocess.STDOUT,text=True,errors="replace")
    print(p.stdout,flush=True)
    p.check_returncode()
    return p.stdout


def verify_volume(expected):
    limit=time.monotonic()+35
    while True:
        try:
            with LOCAL.open(ENDPOINT,timeout=4) as r:
                body=json.load(r)
            break
        except OSError:
            if time.monotonic()>limit:
                raise
            time.sleep(0.5)
    if body["height"]!=2 or len(body["events"])!=2 or body["tip"]!=expected["tip"]:
        raise RuntimeError("Unexpected persistent ledger after restart")
    prev="0"*64
    for i,entry in enumerate(body["events"],1):
        d=entry["event"]
        raw=json.dumps(d,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()
        if (d["previous"]!=prev or d["seq"]!=i or d["verified"] is not False or
            d["execution_authority"] is not False or hashlib.sha256(raw).hexdigest()!=entry["hash"]):
            raise RuntimeError("Entry integrity failure")
        prev=entry["hash"]
    if prev!=body["tip"]:
        raise RuntimeError("Tip integrity failure")
    print("PASS volume • 2 events and independent readback",prev)


def main():
    run(LAB+["config","-q"])
    tests=DOCKER+["-f","compose.tests.yaml"]
    run(tests+["config","-q"])
    try:
        run(tests+["run","--rm","--build","tests"])
        run(LAB+["build"])
        output=run(LAB+["up","--no-color","--abort-on-container-exit",
                        "--exit-code-from","desktop"],capture=True,timeout=360)
        results=[]
        for line in output.splitlines():
            if '{"test": "duplex09"' in line:
                results.append(json.loads(line[line.index('{"test": "duplex09"'):]))
        if len(results)!=1 or results[0]["cursor"]!=2 or "PASS MEDIA010" not in output or "PASS desktop integration" not in output:
            raise RuntimeError("Missing complete browser result")
        run(LAB+["up","--no-deps","--force-recreate","--wait","--wait-timeout","120","studio"])
        verify_volume(results[0])
        print("PASS",PROJECT,"• local qualification only")
    finally:
        # The random lab project is unique to this invocation. Keep its audit volume.
        print("Volume retained for inspection:",PROJECT+"_studio_state")
        run(LAB+["down"],timeout=120)


if __name__=="__main__":
    main()
