"""Reproducible differences between selected local contract functions, on synthetic data."""

import hashlib
import json
import math

import rfc8785

from duplex.native_decision_d1 import _short_option_key, _validate_probabilities
from duplex.native_registry_loader import _semantic_sha256


def probe():
    rows = []
    for name, obj in [
        ("control", {"id": "żółć", "n": 1}),
        ("decimal", {"n": 1.0}),
        ("negative_zero", {"n": -0.0}),
        ("keys_utf16", {"\ue000": 1, "\U00010000": 2}),
    ]:
        n = _semantic_sha256(obj)
        j = "sha256:" + hashlib.sha256(rfc8785.dumps(obj)).hexdigest()
        rows.append(dict(case=name, value=obj, process_envelope=n, jcs=j, match=n == j))
    keys = {k: _short_option_key(k) for k in ("one:local-id", "two:local_id")}
    dist = {"E01": 0.50, "E02": 0.495}
    raw = _validate_probabilities(dist, set(dist))
    return dict(
        scope="extracted_functions_only",
        model_run=False,
        execution_authority=False,
        semantic_sha256=rows,
        short_keys=keys,
        collision=len(set(keys.values())) != len(keys),
        probabilities=dict(
            distribution=dist,
            native_accepts=raw == dist,
            lab_sum_accepts=math.isclose(math.fsum(raw.values()), 1, rel_tol=0, abs_tol=1e-6),
        ),
    )


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2, ensure_ascii=True))
