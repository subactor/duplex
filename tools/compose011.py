"""Explicit local verification of an isolated Compose project. No production config."""
import argparse
import shutil
import hashlib
import json
from pathlib import Path
import secrets
import subprocess
import time
from urllib.request import ProxyHandler, build_opener

ROOT=Path(__file__).resolve().parents[1]
PROJECT="duplex011-check-"+secrets.token_hex(4)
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


def suite(report):
    if not shutil.which("docker"):
        raise RuntimeError("Docker CLI unavailable")
    run(DOCKER+["version"])
    run(LAB+["config","-q"])
    tests=DOCKER+["-f","compose.tests.yaml"]
    run(tests+["config","-q"])
    report["compose_config"]="PASS"
    try:
        run(tests+["run","--rm","--build","tests"])
        report["offline_tests"]="PASS"
        run(LAB+["build"])
        report["build"]="PASS"
        speech=run(LAB+["run","--rm","--no-deps","--entrypoint","python","studio",
                        "-m","studio.score011"],capture=True,timeout=150)
        native=[json.loads(line) for line in speech.splitlines() if line.startswith("{") and '"duplex011-asr"' in line]
        if len(native)!=1 or native[0]["source"]!="synthetic-pl" or not 0<=native[0]["wer"]<1:
            raise RuntimeError("Missing native speech report")
        report["synthetic_pl"]=native[0]
        output=run(LAB+["up","--no-color","--abort-on-container-exit",
                        "--exit-code-from","desktop"],capture=True,timeout=360)
        results=[]
        metrics=[]
        for line in output.splitlines():
            if "DUPLEX_METRICS " in line:
                metrics.append(json.loads(line.split("DUPLEX_METRICS ",1)[1]))
            if '{"test": "duplex09"' in line:
                results.append(json.loads(line[line.index('{"test": "duplex09"'):]))
        if len(results)!=1 or results[0]["cursor"]!=2 or "PASS MEDIA011" not in output or "PASS desktop integration" not in output:
            raise RuntimeError("Missing complete browser result")
        if len(metrics)!=1 or metrics[0]["acks"]<10 or metrics[0]["ocr"]["n"]<2:
            raise RuntimeError("Missing simultaneous metrics")
        report["browser"]=metrics[0]
        report["noVNC_WebRTC"]="PASS"
        run(LAB+["up","--no-deps","--force-recreate","--wait","--wait-timeout","120","studio"])
        verify_volume(results[0])
        report["volume_readback"]="PASS"
    finally:
        # The random lab project is unique to this invocation. Keep its audit volume.
        print("Volume retained for inspection:",PROJECT+"_studio_state")
        run(LAB+["down"],timeout=120)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report",type=Path,help="New local JSON path, never overwritten")
    args=parser.parse_args()
    state=dict(version="0.11.0",project=PROJECT,result="INCOMPLETE",compose_config="NOT_RUN",
               offline_tests="NOT_RUN",build="NOT_RUN",synthetic_pl="NOT_RUN",
               noVNC_WebRTC="NOT_RUN",browser="NOT_RUN",volume_readback="NOT_RUN",
               physical_devices="NOT_RUN",verified=False,execution_authority=False)
    if args.report and args.report.exists():
        parser.error("Choose a new report name")
    try:
        suite(state)
        state["result"]="PASS_LAB"
    except Exception as exc:
        state["error_type"]=type(exc).__name__
        raise
    finally:
        body=json.dumps(state,indent=2,ensure_ascii=False)
        print(body)
        if args.report:
            with args.report.open("x",encoding="utf-8") as out:
                out.write(body+"\n")
    print("PASS",PROJECT,"• local qualification only")


if __name__=="__main__":
    main()
