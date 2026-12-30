"""Mobile-friendliness and camera/microphone selector tests for /studio/media (DUPLEX-017)."""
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


async def test_media_html_and_css_expose_accessible_device_selectors(monkeypatch):
    monkeypatch.setenv("DUPLEX_MEDIA", "1")
    with contextlib.closing(Hub()) as hub, contextlib.closing(Archive(":memory:")) as arc:
        app = app_for(Registry(), arc, hub)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1:8045"
        ) as c:
            html = (await c.get("/studio/media")).text
            css = (await c.get("/studio/media.css")).text

    assert '<meta name="viewport" content="width=device-width, initial-scale=1">' in html
    for needle in (
        'id="facing"',
        'aria-label="Kierunek kamery"',
        'value="environment"',
        'value="user"',
        'id="cameraDevice"',
        'aria-label="Wybierz kamerę"',
        'id="micDevice"',
        'aria-label="Wybierz mikrofon"',
    ):
        assert needle in html, f"missing {needle!r} in media.html"

    assert "box-sizing:border-box" in css
    assert "min-height:44px" in css
    assert "min-width:44px" in css


def test_refresh_devices_populates_and_preserves_selection():
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    media_js = ROOT / "studio/ui/media.js"
    script = f"""
const fs = require("fs");
const vm = require("vm");
function makeSelect(initial) {{
  return {{
    value: initial,
    options: [],
    replaceChildren(...items) {{ this.options = items; }},
  }};
}}
const els = {{
  cameraDevice: makeSelect("cam-2"),
  micDevice: makeSelect("mic-removed"),
  facing: {{ value: "environment" }},
}};
const ctx = {{
  location: {{ protocol: "http:", host: "127.0.0.1:8045" }},
  window: {{ addEventListener() {{}} }},
  document: {{
    getElementById: id => els[id] || {{ textContent: "", setAttribute() {{}}, disabled: false, checked: false, hidden: false }},
    createElement: () => ({{ value: "", textContent: "" }}),
  }},
  navigator: {{
    mediaDevices: {{
      addEventListener() {{}},
      enumerateDevices: async () => [
        {{ kind: "videoinput", deviceId: "cam-1", label: "" }},
        {{ kind: "videoinput", deviceId: "cam-2", label: "USB Back Cam" }},
        {{ kind: "audioinput", deviceId: "mic-1", label: "" }},
        {{ kind: "audiooutput", deviceId: "spk-1", label: "Speaker" }},
      ],
    }},
  }},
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
(async () => {{
  await ctx.refreshDevices();
  const cams = els.cameraDevice.options.map(o => [o.value, o.textContent]);
  const mics = els.micDevice.options.map(o => [o.value, o.textContent]);
  if (JSON.stringify(cams) !== JSON.stringify([["", "Automatyczna"], ["cam-1", "Kamera 1"], ["cam-2", "USB Back Cam"]])) {{
    throw new Error("unexpected cams: " + JSON.stringify(cams));
  }}
  if (els.cameraDevice.value !== "cam-2") {{
    throw new Error("did not preserve camera selection: " + els.cameraDevice.value);
  }}
  if (JSON.stringify(mics) !== JSON.stringify([["", "Automatyczny"], ["mic-1", "Mikrofon 1"]])) {{
    throw new Error("unexpected mics: " + JSON.stringify(mics));
  }}
  if (els.micDevice.value !== "") {{
    throw new Error("did not reset removed mic selection: " + els.micDevice.value);
  }}
}})().catch(err => {{ console.error(err); process.exit(1); }});
"""
    res = subprocess.run([node, "-e", script], capture_output=True, text=True, check=False)
    assert res.returncode == 0, res.stderr or res.stdout
