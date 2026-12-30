"""Explicit local verification of an isolated Compose project. No production config."""
import argparse
import contextlib
import shutil
import hashlib
import json
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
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


def check_port(port):
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        try:
            sock.bind(("127.0.0.1",port))
        except OSError as exc:
            raise RuntimeError(f"Port 127.0.0.1:{port} is already in use") from exc


def verify_volume(expected,endpoint=ENDPOINT):
    limit=time.monotonic()+35
    while True:
        try:
            with LOCAL.open(endpoint,timeout=4) as r:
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


def suite(report,studio_port=8045,vnc_port=6080):
    if not shutil.which("docker"):
        raise RuntimeError("Docker CLI unavailable")
    alt=(studio_port,vnc_port)!=(8045,6080)
    with contextlib.ExitStack() as stack:
        lab=list(LAB)
        # Own image names, so a check never retags the images of the running lab.
        images=[f"{PROJECT}-media:local",f"{PROJECT}-desktop:local"]
        text=f"services:\n  studio:\n    image: {images[0]}\n"
        if alt:
            text+=(
                "    ports: !override\n"
                f'      - "127.0.0.1:{studio_port}:8045"\n'
                f'      - "127.0.0.1:{vnc_port}:6080"\n'
            )
        text+=f"  desktop:\n    image: {images[1]}\n"
        override=stack.enter_context(tempfile.NamedTemporaryFile("w",suffix=".yaml",delete=False,encoding="utf-8"))
        override.write(text)
        override.close()
        override_path=Path(override.name)
        stack.callback(override_path.unlink,missing_ok=True)
        lab+=["-f",str(override_path)]
        run(DOCKER+["version"])
        run(lab+["config","-q"])
        tests=DOCKER+["-f","compose.tests.yaml"]
        run(tests+["config","-q"])
        report["compose_config"]="PASS"
        try:
            run(tests+["run","--rm","--build","tests"])
            report["offline_tests"]="PASS"
            run(lab+["build"])
            report["build"]="PASS"
            speech=run(lab+["run","--rm","--no-deps","--entrypoint","python","studio",
                            "-m","studio.score011"],capture=True,timeout=150)
            native=[json.loads(line) for line in speech.splitlines() if line.startswith("{") and '"duplex011-asr"' in line]
            if len(native)!=1 or native[0]["source"]!="synthetic-pl" or not 0<=native[0]["wer"]<1:
                raise RuntimeError("Missing native speech report")
            report["synthetic_pl"]=native[0]
            output=run(lab+["up","--no-color","--abort-on-container-exit",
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
            run(lab+["up","--no-deps","--force-recreate","--wait","--wait-timeout","120","studio"])
            if alt:
                verify_volume(results[0],endpoint=f"http://127.0.0.1:{studio_port}/studio/live/events")
            else:
                verify_volume(results[0])
            report["volume_readback"]="PASS"
        finally:
            # The random lab project is unique to this invocation. Keep its audit volume.
            print("Volume retained for inspection:",PROJECT+"_studio_state")
            run(lab+["down"],timeout=120)
        # Reached only after success. A failed run keeps its images for diagnosis.
        run(["docker","image","rm",*images,PROJECT+"-tests"],timeout=120)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report",type=Path,help="New local JSON path, never overwritten")
    parser.add_argument("--studio-port",type=int,default=8045,help="Host loopback port for Studio (default 8045)")
    parser.add_argument("--vnc-port",type=int,default=6080,help="Host loopback port for noVNC (default 6080)")
    args=parser.parse_args()
    if not (1<=args.studio_port<=65535 and 1<=args.vnc_port<=65535) or args.studio_port==args.vnc_port:
        parser.error("Ports must be distinct integers in 1..65535")
    state=dict(version="0.11.0",project=PROJECT,result="INCOMPLETE",compose_config="NOT_RUN",
               offline_tests="NOT_RUN",build="NOT_RUN",synthetic_pl="NOT_RUN",
               noVNC_WebRTC="NOT_RUN",browser="NOT_RUN",volume_readback="NOT_RUN",
               physical_devices="NOT_RUN",verified=False,execution_authority=False)
    if args.report and args.report.exists():
        parser.error("Choose a new report name")
    try:
        check_port(args.studio_port)
        check_port(args.vnc_port)
        if (args.studio_port,args.vnc_port)!=(8045,6080):
            suite(state,studio_port=args.studio_port,vnc_port=args.vnc_port)
        else:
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
