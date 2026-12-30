"""Local read-only audit. No package discovery by execution, network or imports of local checkouts."""

import argparse
import json
import shutil
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from studio.registry import Registry
from tools.check_subactor import check

ROOT = Path(__file__).resolve().parents[1]


def main_audit(subactor=None, dockuri=None, github=None):
    report = {
        "scope": "inventory_only",
        "writes": False,
        "python": sys.version.split()[0],
        "docker_cli": "FOUND" if shutil.which("docker") else "MISSING",
        "docker_daemon": "NOT_RUN",
        "compose": "NOT_RUN",
        "execution_authority": False,
        "packages": {},
        "sources": [],
        "projects": {},
    }
    for line in (ROOT / "constraints.txt").read_text().splitlines():
        if "==" not in line:
            continue
        name, pin = line.split("==")
        try:
            v = version(name)
        except PackageNotFoundError:
            v = None
        report["packages"][name] = {
            "reference": pin,
            "installed": v,
            "status": "MATCH" if pin == v else ("DIFFERENT" if v else "MISSING"),
        }
    try:
        r = Registry(ROOT / "registry", ROOT / "samples/faktury")
        report["registry"] = {"status": "CHECKED", "revision": r.revision}
    except Exception:
        report["registry"] = {"status": "REVIEW_REQUIRED"}
    for kind, base in (("subactor", subactor), ("dockuri", dockuri), ("github", github)):
        if not base:
            report[kind] = "NO_PATH"
            continue
        base = Path(base).absolute()
        if not base.is_dir() or base.resolve() != base:
            report[kind] = "ROOT_UNAVAILABLE"
            continue
        report[kind] = "CHECKED"
        if kind == "github":
            for repo in [
                "semcod/koru",
                "semcod/flowguard",
                "tellmesh/uri2flow",
                "wellmanifest/llm",
                "wellmanifest/registry",
                "subactor/twin-graph",
                "dockuri/uripack",
                "uritime/uribus",
                "uritime/urireactor",
            ]:
                r = check(base, dict(path=repo + "/README.md", symbol="", gap="D02", lines=None))
                report["projects"][repo] = r["status"]
            continue
        records = json.loads((ROOT / "atlas" / (kind + "-map.json")).read_bytes())["matches"]
        if kind == "subactor":
            for part in json.loads((ROOT / "atlas/subactor-sources.json").read_bytes()):
                path = part["archive"][:-4] + "/" + part["member"]
                row = dict(path=path, symbol="", gap="D14", lines=None)
                r = check(base, row)
                r["expected_sha256"] = part["source_sha256"]
                if r.get("sha256"):
                    r["status"] = (
                        "SOURCE_MATCH" if r["sha256"] == part["source_sha256"] else "SOURCE_CHANGED"
                    )
                report["sources"].append(r)
        report[kind + "_candidates"] = [check(base, row) for row in records]
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("subactor", "dockuri", "github"):
        p.add_argument("--" + name)
    print(json.dumps(main_audit(**vars(p.parse_args())), ensure_ascii=False, indent=2))
