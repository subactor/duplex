import hashlib
import json

import pytest
import rfc8785

from duplex.contract import Fault
from duplex.core import Hub
from duplex.registry import Catalog


def sha(b):
    return "sha256:" + hashlib.sha256(b).hexdigest()


def catalog(path):
    spec = path / "test.policy"
    spec.write_bytes(b"LAB FIXTURE ONLY")
    data = {
        "authority": "catalog_only_no_execution_grant",
        "grants_execution_authority": False,
        "schema": "wellmanifest.registry/projection/v1",
        "projection_id": "POA_MENU_V1",
        "target_schema": "lab",
        "spec_sha256": sha(spec.read_bytes()),
        "entry_count": 2,
        "ttl": None,
        "entries": [
            {"id": "lab:one", "system": "alpha", "kind": "query", "desc": "report status"},
            {"id": "lab:two", "system": "beta", "kind": "query", "desc": "report version"},
        ],
    }
    proj = path / "reg.json"
    proj.write_text(json.dumps(data))
    meta = path / "reg.meta.json"
    meta.write_text(
        json.dumps(
            {
                "schema": "wellmanifest.registry/sidecar/v1",
                "targetFormat": "repo-json@1",
                "projectionId": "POA_MENU_V1",
                "specSha256": data["spec_sha256"],
                "artifactSha256": sha(proj.read_bytes()),
                "semanticSha256": sha(rfc8785.dumps(data)),
                "entryCount": 2,
                "targetSchema": "lab",
            }
        )
    )
    return proj, meta, spec


async def test_catalog_binding(frame, tmp_path):
    p, m, s = catalog(tmp_path)
    cat = Catalog(p, m, s)
    hub = Hub(catalog=cat)
    f = dict(
        frame,
        registry_id=cat.id,
        registry_revision=cat.revision,
        model="registry-lookup",
        document={"schema": "lab.registry-lookup/v1", "case_id": "a1", "tokens": ["version"]},
    )
    async with hub.running():
        with pytest.raises(Fault, match="REGISTRY_NOT_PINNED"):
            hub.submit(dict(f, registry_revision="wrong"))
        for i, (query, expect) in enumerate(
            [("version", "CANDIDATE"), ("report", "AMBIGUOUS"), ("x", "UNKNOWN")]
        ):
            f["document"]["tokens"] = [query]
            f["message_id"] = "ask" + str(i)
            hub.submit(f)
            out = await hub.wait("c-01", f["message_id"], 2)
            assert out["document"]["classification"] == expect
            assert out["document"]["execution_authority"] is False
            if not i:
                assert out["document"]["matches"][0]["entry_id"] == "lab:two"
    hub.close()
    p.write_bytes(p.read_bytes() + b" ")
    with pytest.raises(Fault):
        Catalog(p, m, s)


async def test_invalid_lookup(frame):
    h = Hub()
    with pytest.raises(Fault, match="CATALOG_REQUIRED"):
        h.submit(
            dict(
                frame,
                model="registry-lookup",
                document={
                    "schema": "lab.registry-lookup/v1",
                    "case_id": "a1",
                    "tokens": ["version"],
                },
            )
        )
    h.close()
