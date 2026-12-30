import json

from conftest import ROOT

from duplex.contract import PROJECTS
from duplex.core import Hub
from tools.local_inventory import inspect


async def test_every_atlas_project_routes_only_as_metadata(frame):
    h = Hub()
    async with h.running():
        for i, project in enumerate(sorted(PROJECTS)):
            cid = f"fixture-{i}"
            h.submit(dict(frame, project=project, conversation_id=cid))
            answer = await h.wait(cid, "m1", 1)
            assert answer["project"] == project and answer["verified"] is False
            assert answer["type"] == "advice" and answer["execution_authority"] is False
        assert h.depth == 0
    h.close()


def test_passive_local_checkout_read(tmp_path):
    p = next(x for x in json.loads((ROOT / "duplex/projects.json").read_bytes()) if x["revision"])
    assert inspect(tmp_path, p)["status"] == "MISSING"
    folder = tmp_path / p["repo"]
    git = folder / ".git"
    git.mkdir(parents=True)
    (git / "HEAD").write_text(p["revision"])
    (folder / "pyproject.toml").write_text("[build-system]")
    result = inspect(tmp_path, p)
    assert result["status"] == "HEAD_MATCH" and result["manifests"]["pyproject.toml"]
    (git / "HEAD").write_text("0" * 40)
    assert inspect(tmp_path, p)["status"] == "HEAD_DIFF"
