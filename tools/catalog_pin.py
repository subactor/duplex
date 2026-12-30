"""Print the fingerprint of an independently trusted, reviewed snapshot."""

import argparse
import json

from duplex.registry import Catalog

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("artifact")
    p.add_argument("sidecar")
    p.add_argument("policy")
    p.add_argument("--catalog-root")
    a = p.parse_args()
    c = Catalog(a.artifact, a.sidecar, a.policy, root=a.catalog_root)
    print(
        json.dumps(
            dict(
                registry_id=c.id,
                registry_revision=c.revision,
                pin=c.pin,
                source_trust="REQUIRES_INDEPENDENT_REVIEW",
            ),
            indent=2,
        )
    )
