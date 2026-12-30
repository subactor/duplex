"""Static Wellmanifest v1 catalog binding and a read-only lexical retrieval model."""

import hashlib
import math
import re
import time
from collections import Counter
from pathlib import Path

import rfc8785

from .contract import LIMIT, Fault, Lookup, encode, parse


def sha(b):
    return "sha256:" + hashlib.sha256(b).hexdigest()


def load(path):
    p = Path(path)
    try:
        if any(q.is_symlink() for q in (p, *p.parents)) or not p.is_file():
            raise Fault("SOURCE_UNSUPPORTED")
        with p.open("rb") as f:
            raw = f.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise Fault("SOURCE_UNSUPPORTED")
        return raw
    except OSError:
        raise Fault("SOURCE_UNAVAILABLE") from None


def pin_for(blobs):
    return sha(encode([sha(raw) for raw in blobs]).encode())


def words(text):
    return set(re.findall(r"\w+", text.casefold()))


class Catalog:
    def __init__(
        self, artifact, sidecar, policy, *, expected_pin=None, valid_until=None, root=None
    ):
        self.paths = tuple(Path(p).absolute() for p in (artifact, sidecar, policy))
        blobs = tuple(load(path) for path in self.paths)
        self.pin = pin_for(blobs)
        self.external_pin = expected_pin is not None
        self.valid_until = valid_until
        if expected_pin is not None and expected_pin != self.pin:
            raise Fault("PIN_MISMATCH")
        if valid_until is not None and (type(valid_until) is not int or valid_until <= time.time()):
            raise Fault("CATALOG_EXPIRED")
        raw, meta_bytes, spec = blobs
        data = parse(raw)
        meta = parse(meta_bytes)
        self.root = Path(root).absolute() if root is not None else None
        self.extras = {}
        self.views = {}
        if (
            meta.get("extraArtifacts", []) != [] or meta.get("sourceDigests", []) != []
        ) and not self.root:
            raise Fault("CATALOG_ROOT_REQUIRED")
        source = self.paths[2].name
        if self.root is not None:
            base = self.root
            if (
                not base.is_dir()
                or base.resolve() != base
                or any(p.resolve() != p or not p.is_relative_to(base) for p in self.paths)
                or self.paths[1] != Path(str(self.paths[0]) + ".meta.json")
            ):
                raise Fault("CATALOG_PATH")
            source = self.paths[2].relative_to(base).as_posix()
            if data.get("source_dsl") != source:
                raise Fault("SPEC_BINDING")
            extras = meta.get("extraArtifacts", [])
            if not isinstance(extras, list) or len(extras) > 16:
                raise Fault("EXTRA_COUNT")
            for x in extras:
                rel = x.get("path") if isinstance(x, dict) else None
                if (
                    not isinstance(rel, str)
                    or not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", rel)
                    or any(v in (".", "..") for v in rel.split("/"))
                    or (base / rel) in self.extras
                    or (base / rel) in self.paths
                ):
                    raise Fault("EXTRA_PATH")
                if sha(load(base / rel)) != x.get("artifactSha256"):
                    raise Fault("EXTRA_DRIFT")
                self.extras[base / rel] = x["artifactSha256"]
            sources = meta.get("sourceDigests", [])
            if not isinstance(sources, list) or len(sources) > 64:
                raise Fault("SOURCE_COUNT")
            approved = {}
            for x in sources:
                rel = x.get("path") if isinstance(x, dict) else None
                if (
                    not isinstance(rel, str)
                    or not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", rel)
                    or any(v in (".", "..") for v in rel.split("/"))
                    or (base / rel) in self.extras
                    or (base / rel) in self.paths
                ):
                    raise Fault("SOURCE_PATH")
                raw_source = load(base / rel)
                if sha(raw_source) != x.get("sha256"):
                    raise Fault("SOURCE_DIGEST")
                approved[rel] = x["sha256"]
                self.extras[base / rel] = x["sha256"]
            if data.get("target_schema") == "willapx.faktury2/view-metadata/v1":
                rows = data.get("entries")
                if not isinstance(rows, list) or len(rows) != len(sources) or len(rows) != 2:
                    raise Fault("VIEW_COUNT")
                ids = set()
                for row in rows:
                    if not isinstance(row, dict):
                        raise Fault("VIEW_SOURCE")
                    src = row.get("source_path")
                    if (
                        not isinstance(src, str)
                        or src not in approved
                        or approved.pop(src) != row.get("content_sha256")
                    ):
                        raise Fault("VIEW_SOURCE")
                    origin = parse(load(base / src))
                    u = origin.get("uri")
                    if (
                        not isinstance(u, str)
                        or not u.startswith("urn:example:dockuri:view:")
                        or u in ids
                    ):
                        raise Fault("VIEW_URN")
                    ids.add(u)
                    if (
                        not isinstance(origin.get("id"), str)
                        or not re.fullmatch(r"urn:example:dockuri:view:[a-z0-9._-]+:v[0-9]+", u)
                        or any(
                            not isinstance(origin.get(k), str)
                            or not re.fullmatch("[0-9a-f]{64}", origin[k])
                            for k in ("revision", "sha256")
                        )
                    ):
                        raise Fault("VIEW_SOURCE")
                    self.views[origin["id"]] = {k: origin[k] for k in ("uri", "revision", "sha256")}
                    if any(
                        row.get(k) != origin.get(k) for k in ("uri", "id", "kind", "effects")
                    ) or row.get("effects") != ["read"]:
                        raise Fault("VIEW_SOURCE")
            if (
                meta.get("target", self.paths[0].relative_to(base).as_posix())
                != self.paths[0].relative_to(base).as_posix()
            ):
                raise Fault("TARGET_BINDING")
            from .native_registry_loader import RegistryVerificationError, verify_projection_strict

            try:
                native = verify_projection_strict(self.paths[0], root=base)
            except (RegistryVerificationError, ValueError, OSError) as exc:
                raise Fault("NATIVE_PROJECTION_MISMATCH") from exc
            if native != {"projection": data, "sidecar": meta}:
                raise Fault("NATIVE_PROJECTION_MISMATCH")
        if self.root is None and data.get("target_schema") == "willapx.faktury2/view-metadata/v1":
            raise Fault("CATALOG_ROOT_REQUIRED")
        self.revision = sha(raw)
        self.id = data.get("projection_id")
        if not (
            data.get("schema") == "wellmanifest.registry/projection/v1"
            and meta.get("schema") == "wellmanifest.registry/sidecar/v1"
            and meta.get("targetFormat") == "repo-json@1"
            and data.get("authority") == "catalog_only_no_execution_grant"
            and data.get("grants_execution_authority") is False
            and data.get("ttl") is None
            and isinstance(self.id, str)
            and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}", self.id)
            and isinstance(data.get("target_schema"), str)
            and data["target_schema"]
            and meta.get("source", source) == source
            and isinstance(meta.get("target", self.paths[0].name), str)
            and Path(meta.get("target", self.paths[0].name)).name == self.paths[0].name
            and data.get("source_dsl", source) == source
            and meta.get("projectionId") == self.id
            and meta.get("targetSchema") == data.get("target_schema")
            and meta.get("specSha256") == data.get("spec_sha256") == sha(spec)
            and meta.get("artifactSha256") == self.revision
            and meta.get("semanticSha256") == sha(rfc8785.dumps(data))
        ):
            raise Fault("PROJECTION_MISMATCH")
        items = data.get("entries")
        if type(data.get("entry_count")) is not int or type(meta.get("entryCount")) is not int:
            raise Fault("COUNT_MISMATCH")
        if (
            not isinstance(items, list)
            or len(items) != data["entry_count"]
            or meta["entryCount"] != len(items)
        ):
            raise Fault("COUNT_MISMATCH")
        self.rows = {}
        self.df = Counter()
        for item in items:
            if (
                not isinstance(item, dict)
                or not isinstance(item.get("desc", ""), str)
                or not isinstance(item.get("triggers", []), list)
                or any(not isinstance(value, str) for value in item.get("triggers", []))
            ):
                raise Fault("BAD_ENTRY")
            if item.get("grants_execution_authority", False) is not False:
                raise Fault("ENTRY_AUTHORITY")
            if (
                data["target_schema"] == "wellmanifest.poa/registry/v1"
                or item.get("source_kind") == "poa-process"
            ):
                effects = item.get("effects")
                if (
                    len(items) > 64
                    or not isinstance(effects, list)
                    or not effects
                    or not all(v in ("pure", "read") for v in effects)
                ):
                    raise Fault("NOT_READ_ONLY_POA")
            key = item.get("id")
            if not isinstance(key, str) or not key or len(key) > 256 or key in self.rows:
                raise Fault("BAD_ID")
            features = words(" ".join([key, item.get("desc", ""), *item.get("triggers", [])]))
            self.rows[key] = (item.get("system"), item.get("kind"), features)
            self.df.update(features)

    def status(self):
        if self.valid_until is not None and self.valid_until <= time.time():
            return "CATALOG_EXPIRED"
        try:
            if any(sha(load(p)) != h for p, h in self.extras.items()):
                return "EXTRA_DRIFT"
            if pin_for(tuple(load(path) for path in self.paths)) != self.pin:
                return "SOURCE_DRIFT"
        except Fault as e:
            return e.code
        return "PIN_MATCH" if self.external_pin else "SNAPSHOT_ONLY"

    def verify(self, frame):
        state = self.status()
        if state not in ("PIN_MATCH", "SNAPSHOT_ONLY"):
            raise Fault(state)
        if frame["registry_id"] != self.id or frame["registry_revision"] != self.revision:
            raise Fault("REGISTRY_NOT_PINNED")

    def rank(self, q: Lookup):
        state = self.status()
        if state not in ("PIN_MATCH", "SNAPSHOT_ONLY"):
            raise Fault(state)
        # No model credentials or live URI resolution. Do not select on a tie.
        tokens = {w for term in q.tokens for w in words(term)}
        matches = []
        for key, (system, kind, features) in self.rows.items():
            if q.entry_id and q.entry_id != key:
                continue
            if q.system and q.system != system:
                continue
            if q.kind and q.kind != kind:
                continue
            found = tokens & features
            if q.tokens and not found:
                continue
            score = sum(
                1 + math.log((1 + len(self.rows)) / (1 + self.df[t])) for t in sorted(found)
            )
            matches.append((round(score, 6), key))
        matches.sort(key=lambda pair: (-pair[0], pair[1]))
        decision = (
            "UNKNOWN"
            if not matches
            else (
                "AMBIGUOUS" if len(matches) > 1 and matches[0][0] == matches[1][0] else "CANDIDATE"
            )
        )
        return {
            "schema": "lab.registry-match/v1",
            "case_id": q.case_id,
            "classification": decision,
            "matches": [{"entry_id": k, "score": s} for s, k in matches[:5]],
            "total": len(matches),
            "execution_authority": False,
        }
