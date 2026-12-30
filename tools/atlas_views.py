"""Read the original r6.82 archive as data, verify both view layers separately."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path, PurePosixPath

from duplex.contract import parse
from duplex.registry import Catalog

BASE = "development/walidacja/r645/adoption/FakturApp2/source/"
SHA = "c9c70d2f1f4d14989c5e11832f3fda260562523b3613fb47c0c3d844caef1fc9"
ROOT = Path(__file__).resolve().parents[1] / "samples/faktury"


def check(ok):
    if not ok:
        raise ValueError("atlas validation failed")


def audit(filename):
    with open(filename, "rb") as f:
        check(hashlib.file_digest(f, "sha256").hexdigest() == SHA)
    with zipfile.ZipFile(filename) as z:

        def read(name):
            p = PurePosixPath(name)
            check(not p.is_absolute() and ".." not in p.parts)
            info = z.getinfo(BASE + str(p))
            check(info.file_size < 8_000_000)
            return z.read(info)

        projection = ROOT / "projection/generated/views.json"
        for p in ROOT.rglob("*"):
            if p.is_file():
                check(read(p.relative_to(ROOT).as_posix()) == p.read_bytes())
        cat = Catalog(
            projection,
            Path(str(projection) + ".meta.json"),
            ROOT / "projection/views.registry.policy",
            root=ROOT,
        )
        base = parse(read("registry-native.json"))
        check(base["executionAuthority"] is False)
        for obj in base["artifacts"].values():
            check(hashlib.sha256(read(obj["file"])).hexdigest() == obj["sha256"])
        views = parse(read("federation/resolved.json"))
        check(views["readOnly"] is True and set(views["views"]) == set(base["views"]))
        mapped = []
        for row in parse(projection.read_bytes())["entries"]:
            urn = row["uri"]
            desc = parse(read(row["source_path"]))
            entry = views["views"][urn]
            check(entry["revision"] == desc["revision"])
            for part in entry["representations"].values():
                check(hashlib.sha256(read(part["file"])).hexdigest() == part["sha256"])
            svg = entry["representations"]["svgdoc.svg"]
            check(svg["sha256"] == desc["sha256"])
            original = base["artifacts"][base["views"][urn]["representations"]["svgdoc"]]
            mapped.append(
                dict(
                    urn=urn,
                    revision=desc["revision"],
                    base_svg=original["sha256"],
                    resolved_svg=svg["sha256"],
                    representations=len(entry["representations"]),
                )
            )
        return dict(
            archive_sha256=SHA,
            member_root=BASE,
            checked_base_files=len(base["artifacts"]),
            explicit_false=sum(
                a.get("executionAuthority") is False for a in base["artifacts"].values()
            ),
            projection_pin=cat.pin,
            projection_id=cat.id,
            verified_extras=len(cat.extras),
            views=mapped,
            source_application_executed=False,
            execution_authority=False,
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("archive")
    print(json.dumps(audit(p.parse_args().archive), indent=2))
