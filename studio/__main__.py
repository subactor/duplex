"""Explicit, local commands for the editable data packages."""

import argparse
import contextlib
import json
import sys
from pathlib import Path

from duplex import format_version
from duplex.contract import Fault, parse, wire
from duplex.registry import load

from .archive import Archive
from .flow import Brief, Build, Intent, compare, interpret, preview, propose
from .registry import Registry


def read_doc(path):
    return parse(load(Path(path).absolute()))


def request(reg, brief, flow, drafts):
    return Build.model_validate(
        {
            "schema": "lab.preview/v1",
            "flow": flow,
            "registry_revision": reg.revision,
            "brief": brief,
            "drafts": [read_doc(n) for n in drafts],
        }
    )


def print_json(x):
    print(json.dumps(x, ensure_ascii=False, indent=2))


def export(out, b):
    dest = Path(out)
    dest.mkdir(parents=True, exist_ok=False)
    (dest / "portfolio.json").write_text(
        json.dumps(b, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for name, part in b["artifacts"].items():
        (dest / (name + "." + part["format"] + ".txt")).write_bytes(part["content"].encode())
    for item in b["requests"]:
        (dest / (item["node"] + ".request.json")).write_text(
            json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )


def tui(reg):
    print("REGISTRY STUDIO  /  0.11    ·    LOKALNIE")
    flows = list(reg.flows)
    while True:
        print(
            "\n"
            + "\n".join(f"  {n + 1}. {reg.flows[k].label}   [{k}]" for n, k in enumerate(flows))
        )
        s = input("Numer przepływu lub q > ").strip()
        if s == "q":
            return
        if not s.isdecimal() or not 1 <= int(s) <= len(flows):
            continue
        f = reg.flows[flows[int(s) - 1]]
        reg.verify()
        print(f.reference)
        for node in reg.graphs[f.id]["nodes"]:
            print(
                f"  {node['id']}  ←  {', '.join(node['depends_on']) or 'Registry'}  ·  {node['payload']['format']}"
            )
        path = input("Plik brief JSON do podglądu albo Enter > ").strip()
        if path:
            b = preview(reg, request(reg, read_doc(path), f.id, []))
            for n, item in b["artifacts"].items():
                print(f"  {n}   {item['bytes']} B   {item['urn']}")
            print("Status DRAFT · odbiór UNKNOWN")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("-V", "--version", action="version", version=format_version(p.prog))
    p.add_argument("--root", default="registry")
    p.add_argument("--reference", default="samples/faktury")
    p.add_argument("--pin", help="Independent SHA-256 of canonical package lock")
    sub = p.add_subparsers(dest="cmd", required=True)
    for k in ("check", "lock", "tui"):
        sub.add_parser(k)
    for k in ("preview", "decision", "compare", "voice"):
        t = sub.add_parser(k)
        t.add_argument("input")
        if k == "preview":
            t.add_argument("--flow", required=True)
            t.add_argument("--out")
            t.add_argument("--draft", action="append", default=[])
        if k == "compare":
            t.add_argument("answer")
    server = sub.add_parser("serve")
    server.add_argument("--state", default=".studio-state")
    server.add_argument("--port", default=8045, type=int)
    server.add_argument(
        "--container", action="store_true", help="For the loopback-published Compose service only"
    )
    a = p.parse_args()
    reg = Registry(a.root, a.reference, candidate=a.cmd == "lock", expected=a.pin)
    if a.cmd == "lock":
        return print_json(reg.lock)
    if a.cmd == "check":
        return print_json(reg.index())
    if a.cmd == "tui":
        return tui(reg)
    if a.cmd == "serve":
        import uvicorn

        from duplex.core import Hub
        from duplex.origin import OriginPolicy

        from .server import app_for

        policy = OriginPolicy.from_env()
        root = Path(a.state)
        root.mkdir(exist_ok=True, parents=True)
        if root.resolve() != root.absolute():
            raise Fault("STATE_PATH")
        uvicorn_kwargs = dict(
            host="0.0.0.0" if a.container else "127.0.0.1",
            port=a.port,
            access_log=False,
            proxy_headers=policy.proxy_headers,
            ws_max_size=262144,
        )
        if policy.forwarded_allow_ips is not None:
            uvicorn_kwargs["forwarded_allow_ips"] = policy.forwarded_allow_ips
        with (
            contextlib.closing(Hub(root / "history.db")) as h,
            contextlib.closing(Archive(root / "studio.db")) as arc,
        ):
            uvicorn.run(app_for(reg, arc, h, origin_policy=policy), **uvicorn_kwargs)
        return
    source = read_doc(a.input)
    if a.cmd == "voice":
        return print_json(interpret(reg, Intent.model_validate(source)))
    brief = Brief.model_validate(source)
    if a.cmd == "decision":
        return print_json(propose(reg, brief))
    if a.cmd == "compare":
        return print_json(compare(reg, brief, read_doc(a.answer)))
    b = preview(reg, request(reg, wire(brief), a.flow, a.draft))
    if a.out:
        export(a.out, b)
        return print(b["urn"])
    print_json(b)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(exc.code if isinstance(exc, Fault) else "INVALID_DOCUMENT_OR_PATH")
