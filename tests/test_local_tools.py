import pytest

from duplex.contract import Fault
from studio.registry import Registry
from tools.contract_probe import probe
from tools.flow_proposal import propose


def test_local_differences():
    x = probe()
    assert [r["match"] for r in x["semantic_sha256"]] == [True, False, False, False]
    assert x["collision"] and x["probabilities"]["native_accepts"]
    assert x["probabilities"]["lab_sum_accepts"] is False


def test_new_flow_candidate(tmp_path):
    base = Registry()
    target = tmp_path / "local"
    x = propose(base, target, "portal", "local", "inspect", "Lokalnie")
    base.verify()
    assert x["activated"] is False and "local" not in base.flows
    candidate = Registry(target, expected=x["candidate_revision"])
    assert "local" in candidate.flows and base.revision != candidate.revision
    with pytest.raises(Fault):
        propose(base, target, "portal", "second", "inspect", "Lokalnie")
    candidate.verify()


@pytest.mark.parametrize("name", ["../other", "portal", "cards", "bad_name"])
def test_no_overwrite(tmp_path, name):
    with pytest.raises(Fault):
        propose(Registry(), tmp_path / "new", "portal", name, "inspect", "Lokalnie")
    assert not list(tmp_path.iterdir())
