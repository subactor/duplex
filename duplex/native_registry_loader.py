"""Offline subset of process-envelope.zip / src/process_envelope/registry_loader.py. No actions or network."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


class RegistryVerificationError(RuntimeError):
    """Raised when a registry projection fails integrity or authority checks."""

    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(f"{code}: {message}")


def _sha256_bytes(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def _semantic_sha256(envelope: dict[str, Any]) -> str:
    raw = json.dumps(envelope, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
        "utf-8"
    )
    return _sha256_bytes(raw)


def _check_no_symlink(path: Path, root: Path) -> None:
    cur = path
    root_resolved = root.resolve()
    while True:
        if cur.is_symlink():
            raise RegistryVerificationError("REG-SEC-001", f"Symlink path forbidden: {cur}")
        if cur == root or cur.resolve() == root_resolved or cur == cur.parent:
            break
        cur = cur.parent


def _resolve_within(root: Path, rel_or_path: Path | str, code: str) -> Path:
    root_resolved = root.resolve()
    cand = (
        (root / rel_or_path)
        if not isinstance(rel_or_path, Path) or not rel_or_path.is_absolute()
        else rel_or_path
    )
    resolved = cand.resolve()
    if not resolved.is_relative_to(root_resolved):
        raise RegistryVerificationError("REG-SEC-001", f"Path escapes root: {rel_or_path}")
    _check_no_symlink(cand, root)
    if not resolved.is_file():
        raise RegistryVerificationError(code, f"Missing file: {rel_or_path}")
    return resolved


def verify_projection_strict(
    projection_path: Path | str, root: Path | str | None = None
) -> dict[str, Any]:
    """Verify projection, sidecar, DSL spec SHA-256, and extraArtifacts fail-closed."""
    if root is None:
        raise ValueError("explicit root required")
    repo_root = Path(root).resolve()
    proj_path = _resolve_within(repo_root, projection_path, "REG-DRIFT-001")
    meta_path = _resolve_within(repo_root, Path(str(proj_path) + ".meta.json"), "REG-DRIFT-001")

    proj_bytes = _bound(proj_path)
    actual_artifact_sha = _sha256_bytes(proj_bytes)
    try:
        proj_doc = json.loads(proj_bytes.decode("utf-8"))
        meta_doc = json.loads(_bound(meta_path).decode("utf-8"))
    except Exception as exc:
        raise RegistryVerificationError(
            "REG-DRIFT-001", f"Invalid JSON in projection or sidecar: {exc}"
        ) from exc

    if (
        not isinstance(proj_doc, dict)
        or proj_doc.get("schema") != "wellmanifest.registry/projection/v1"
    ):
        raise RegistryVerificationError("REG-DRIFT-001", "Unexpected projection schema.")
    if (
        proj_doc.get("authority") != "catalog_only_no_execution_grant"
        or proj_doc.get("grants_execution_authority") is not False
    ):
        raise RegistryVerificationError(
            "REG-AUTH-001",
            "Projection must declare authority='catalog_only_no_execution_grant' and grants_execution_authority=false.",
        )
    if (
        not isinstance(meta_doc, dict)
        or meta_doc.get("schema") != "wellmanifest.registry/sidecar/v1"
    ):
        raise RegistryVerificationError("REG-DRIFT-001", "Invalid sidecar schema.")
    if meta_doc.get("artifactSha256") != actual_artifact_sha:
        raise RegistryVerificationError(
            "REG-DRIFT-001", f"{proj_path.name}: artifactSha256 mismatch."
        )
    if meta_doc.get("semanticSha256") != _semantic_sha256(proj_doc):
        raise RegistryVerificationError(
            "REG-DRIFT-001", f"{proj_path.name}: semanticSha256 mismatch."
        )
    if meta_doc.get("specSha256") != proj_doc.get("spec_sha256"):
        raise RegistryVerificationError(
            "REG-DRIFT-001", f"{proj_path.name}: specSha256 mismatch vs projection."
        )

    source_dsl = proj_doc.get("source_dsl")
    if not isinstance(source_dsl, str) or not source_dsl.strip():
        raise RegistryVerificationError("REG-DRIFT-001", "Projection missing source_dsl.")
    spec_path = _resolve_within(repo_root, source_dsl, "REG-DRIFT-001")
    if _sha256_bytes(_bound(spec_path)) != meta_doc.get("specSha256"):
        raise RegistryVerificationError(
            "REG-DRIFT-001", f"{source_dsl}: specSha256 drifted from sidecar."
        )

    for extra in meta_doc.get("extraArtifacts", []):
        if not isinstance(extra, dict) or not extra.get("path"):
            raise RegistryVerificationError("REG-DRIFT-001", "Malformed extraArtifacts entry.")
        extra_path = _resolve_within(repo_root, str(extra["path"]), "REG-DRIFT-001")
        if _sha256_bytes(_bound(extra_path)) != extra.get("artifactSha256"):
            raise RegistryVerificationError(
                "REG-DRIFT-001", f"Extra artifact drifted: {extra['path']}"
            )

    return {"projection": proj_doc, "sidecar": meta_doc}


def _bound(path):
    from .registry import load

    return load(path)
