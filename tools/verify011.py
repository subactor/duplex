"""Check package contents. Integrity against the manifest, not proof of authorship."""
import hashlib
import json
from pathlib import Path, PurePosixPath


def verify(manifest, read):
    if manifest["version"] != "0.11.0" or manifest["execution_authority"] is not False:
        raise ValueError("VERSION")
    for path, want in manifest["files"].items():
        p=PurePosixPath(path)
        if p.is_absolute() or ".." in p.parts or "\\" in path or ":" in path:
            raise ValueError("PATH")
        raw=read(path)
        if hashlib.sha256(raw).hexdigest()!=want:
            raise ValueError("DRIFT "+path)
    return len(manifest["files"])


def main():
    root=Path(__file__).resolve().parents[1]
    def safe(path):
        f=root/path
        if f.is_symlink() or f.resolve()!=f:
            raise ValueError("PATH")
        return f.read_bytes()
    print("OK",verify(json.loads(safe("MANIFEST.json")),safe),"entries")


if __name__=="__main__":
    main()
