"""Read-only local discovery, never imports project code or clones anything."""

import argparse
import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


def inspect(root, repo):
    root = root.resolve()
    repo_path = root / repo["repo"]
    if not repo_path.is_dir() or not repo_path.resolve().is_relative_to(root):
        return dict(project=repo["repo"], status="MISSING")
    known = [
        "pyproject.toml",
        "package.json",
        "Cargo.toml",
        "go.mod",
        "composer.json",
        "README.md",
        "policy.json",
    ]
    evidence = {}
    for name in known:
        f = repo_path / name
        if f.is_file() and not f.is_symlink() and f.stat().st_size <= 2_000_000:
            evidence[name] = hashlib.sha256(f.read_bytes()).hexdigest()
    git = repo_path / ".git"
    rev = None

    def safe_read(p):
        return (
            p.read_text().strip()
            if p.is_file()
            and p.resolve().is_relative_to(repo_path.resolve())
            and p.stat().st_size < 2048
            else None
        )

    h = safe_read(git / "HEAD")
    if h and h.startswith("ref: refs/"):
        h = safe_read(git / h[5:])
    if h and len(h) == 40 and all(c in "0123456789abcdef" for c in h):
        rev = h
    expected = repo.get("revision")
    status = (
        ("HEAD_MATCH" if rev == expected else "HEAD_DIFF") if rev and expected else "UNVERIFIED"
    )
    return dict(
        project=repo["repo"], status=status, head=rev, atlas_revision=expected, manifests=evidence
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--root", type=Path, required=True, help="directory containing OWNER/REPO subdirectories"
    )
    a = parser.parse_args()
    projs = json.loads((BASE / "duplex/projects.json").read_text(encoding="utf-8"))
    print(json.dumps([inspect(a.root, p) for p in projs], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
