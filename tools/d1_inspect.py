"""Read local Subactor functions as text/AST only. No imports from the checkout."""

import argparse
import ast
import hashlib
import json
from pathlib import Path

from tools.check_subactor import check

SPECS = {
    "doctor-agent/src/ifuri_doctor/d1_advisor.py": ["_build_d1_arguments", "_check_prediction"],
    "guard-agent/guard_agent/d1_advisor.py": ["_build_d1_arguments", "_summarize_cycle"],
    "process-envelope/src/process_envelope/registry_loader.py": ["verify_projection_strict"],
    "queue-agent/src/queue_agent/d1_advisor.py": [
        "_build_d1_arguments",
        "advise_queue_snapshot",
        "_deterministic_fallback",
    ],
    "process-envelope/src/process_envelope/decision_d1.py": [
        "D1DecisionClient.build_decide_packet",
        "D1DecisionClient.build_decide_payload",
        "_validate_probabilities",
    ],
}


def probe(root):
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("directory required")
    root = root.resolve()
    out = []
    for path, symbols in SPECS.items():
        row = check(root, dict(path=path, symbol="", lines=None, gap="D14"))
        if row["status"] == "FILE_ONLY":
            try:
                raw = (root / path).read_bytes()
                if hashlib.sha256(raw).hexdigest() != row["sha256"]:
                    raise ValueError()
                names = {}

                def scan(body, prefix="", *, symbols=symbols, names=names):
                    for n in body:
                        if isinstance(n, ast.ClassDef):
                            scan(n.body, n.name + ".")
                        elif (
                            isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                            and prefix + n.name in symbols
                        ):
                            names[prefix + n.name] = {
                                "positional": [a.arg for a in n.args.posonlyargs + n.args.args],
                                "keyword": [a.arg for a in n.args.kwonlyargs],
                                "async": isinstance(n, ast.AsyncFunctionDef),
                            }

                scan(ast.parse(raw).body)
                row.update(
                    signatures=names,
                    status="AST_FOUND" if set(names) == set(symbols) else "API_DIFF",
                )
            except (ValueError, SyntaxError, RecursionError, OSError):
                row["status"] = "UNREADABLE"
        out.append(row)
    return {"native_status": "NOT_RUN", "files": out}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    print(json.dumps(probe(p.parse_args().root), indent=2))
