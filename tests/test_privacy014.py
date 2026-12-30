"""Privacy, retention, and third-party consent disclosure tests (DUPLEX-014)."""
from __future__ import annotations

import contextlib
import shutil
import subprocess
from pathlib import Path

import httpx
import pytest

from duplex.core import Hub
from studio.archive import Archive
from studio.registry import Registry
from studio.server import app_for

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "http://127.0.0.1:8045"


async def test_privacy_endpoints_and_media_copy(monkeypatch):
    monkeypatch.setenv("DUPLEX_MEDIA", "1")
    reg = Registry()
    with contextlib.closing(Hub()) as hub, contextlib.closing(Archive(":memory:")) as arc:
        app = app_for(reg, arc, hub)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url=ORIGIN
        ) as c:
            media_html = (await c.get("/studio/media")).text
            assert "127.0.0.1" not in media_html
            assert 'href="/studio/privacy"' in media_html
            assert 'id="processingNotice"' in media_html
            assert 'id="targetHost"' in media_html

            page = await c.get("/studio/privacy")
            assert page.status_code == 200
            assert "no-store" in page.headers["cache-control"]
            assert page.headers["referrer-policy"] == "no-referrer"
            assert "camera=()" in page.headers["permissions-policy"]
            for needle in ("RAM", "access_log=False", "4096", "DUPLEX_SESSION_MAX_SECONDS", "PENDING_OWNER_REVIEW"):
                assert needle in page.text, f"missing {needle!r} in privacy.html"

            data_resp = await c.get("/studio/privacy.json")
            assert data_resp.status_code == 200
            assert "no-store" in data_resp.headers["cache-control"]
            body = data_resp.json()
            assert body["schema"] == "subactor.duplex/privacy-policy/v1"
            assert body["external_services"] is False
            assert body["access_log"] is False
            assert body["media_persistence"] == "ram_only"
            assert body["registry_writes_from_media"] is False
            assert body["sqlite_stores"]["live_event_limit"] == 4096
            assert body["third_party_consent_owner_review"] == "PENDING_OWNER_REVIEW"
            assert body["verified"] is False
            assert body["execution_authority"] is False

        assert hub.depth == 0
        assert arc.recent(reg) == []


def test_update_privacy_notice_adapts_to_loopback_and_https():
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    media_js = ROOT / "studio/ui/media.js"
    script = f"""
const fs = require("fs");
const vm = require("vm");
const assert = require("node:assert/strict");

function runFor(loc) {{
  const dom = {{}};
  const get = id => (dom[id] ||= {{ id, textContent: "", value: "", checked: false, disabled: false, hidden: false, setAttribute() {{}} }});
  const ctx = {{
    location: loc,
    window: {{ addEventListener() {{}} }},
    document: {{ getElementById: get, addEventListener() {{}} }},
    setTimeout: () => 1,
    clearTimeout: () => {{}},
    setInterval: () => 1,
    clearInterval: () => {{}},
    performance: {{ now: () => 0 }},
    Quality: {{ sample: () => 0 }},
    console,
  }};
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync({str(media_js)!r}, "utf8"), ctx);
  return dom;
}}

const localDom = runFor({{ protocol: "http:", host: "127.0.0.1:8045", hostname: "127.0.0.1" }});
assert.equal(localDom.targetHost.textContent, "127.0.0.1:8045");
assert.ok(localDom.processingNotice.textContent.includes("lokalnym serwerze (127.0.0.1:8045)"));

const remoteDom = runFor({{ protocol: "https:", host: "duplex.example.com", hostname: "duplex.example.com" }});
assert.equal(remoteDom.targetHost.textContent, "duplex.example.com");
assert.ok(remoteDom.processingNotice.textContent.includes("serwerze Duplex (duplex.example.com, HTTPS/WSS)"));
assert.ok(!remoteDom.processingNotice.textContent.includes("127.0.0.1"));
"""
    res = subprocess.run([node, "-e", script], capture_output=True, text=True, check=False)
    assert res.returncode == 0, res.stderr or res.stdout
