"""Create a separate candidate registry. Never replace or activate a running revision."""

import argparse
import json
import re
from pathlib import Path

from duplex.contract import Fault, wire
from studio.registry import Flow, Registry


def propose(base, destination, source, name, purpose, label):
    base.verify()
    target = Path(destination).absolute()
    if (
        target.resolve() != target
        or target.parent.resolve() != target.parent
        or any(target == p or p in target.parents for p in (base.root, base.ref))
        or target.exists()
        or not target.parent.is_dir()
    ):
        raise Fault("NEW_DIRECTORY_REQUIRED")
    if (
        source not in base.flows
        or not re.fullmatch(r"[a-z][a-z0-9-]{0,47}", name)
        or name in base.packages
    ):
        raise Fault("FLOW_NAME")
    if len(base.flows) >= 13:
        raise Fault("FLOW_COUNT")
    data = dict(wire(base.flows[source]), id=name, label=label, purpose=purpose, version="1.0.0")
    Flow.model_validate(data)
    target.mkdir()
    for d in ("packages", "templates"):
        (target / d).mkdir()
    for path, raw in base.blobs.items():
        (target / path).write_bytes(raw)

    def dump(path, value):
        with path.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(value, out, ensure_ascii=False, indent=2)
            out.write("\n")

    dump(target / "packages" / (name + ".json"), data)
    candidate = Registry(target, base.ref, candidate=True)
    dump(target / "registry.lock.json", candidate.lock)
    new = Registry(target, base.ref, expected=candidate.revision)
    base.verify()
    return dict(
        schema="lab.package-proposal/v1",
        previous_revision=base.revision,
        candidate_revision=new.revision,
        new_flow=name,
        based_on=source,
        graph=new.graphs[name],
        new_options=sorted(new.flows),
        execution_authority=False,
        activated=False,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", default="registry")
    p.add_argument("--reference", default="samples/faktury")
    p.add_argument("--from-flow", required=True)
    for k in ("name", "purpose", "label", "out"):
        p.add_argument("--" + k, required=True)
    a = p.parse_args()
    print(
        json.dumps(
            propose(Registry(a.root, a.reference), a.out, a.from_flow, a.name, a.purpose, a.label),
            ensure_ascii=False,
            indent=2,
        )
    )
