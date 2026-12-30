"""Network drop, tab sleep, speech gap marker, and session resume tests (DUPLEX-013)."""
from __future__ import annotations

import contextlib
import json
import shutil
import subprocess
import time
from pathlib import Path

import httpx
import pytest
from starlette.testclient import TestClient

from duplex.core import Hub
from studio import speech
from studio.archive import Archive
from studio.registry import Registry
from studio.server import app_for

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "http://127.0.0.1:8045"


class _MockRecognizer:
    def AcceptWaveform(self, _raw):
        return False

    def PartialResult(self):
        return json.dumps({"partial": "test"})

    def Result(self):
        return json.dumps({"text": "ok"})

    def FinalResult(self):
        return json.dumps({"text": "final-at-limit"})


def test_session_max_seconds_validation():
    assert speech.max_seconds({}) == 300
    assert speech.max_seconds({"DUPLEX_SESSION_MAX_SECONDS": "600"}) == 600
    assert speech.max_seconds({"DUPLEX_SESSION_MAX_SECONDS": "30"}) == 30
    assert speech.max_seconds({"DUPLEX_SESSION_MAX_SECONDS": "3600"}) == 3600
    for bad in ("0", "29", "3601", "-5", "abc", "12.5"):
        with pytest.raises(ValueError, match="INVALID_SESSION_LIMIT"):
            speech.max_seconds({"DUPLEX_SESSION_MAX_SECONDS": bad})


def test_speech_ws_session_limit_finalizes_and_releases_lock(monkeypatch):
    monkeypatch.setenv("DUPLEX_MEDIA", "1")
    monkeypatch.setattr(speech, "offline", _MockRecognizer)
    # Return a 1-second integer limit so frame 1 succeeds and frame 2 crosses the limit.
    monkeypatch.setattr(speech, "max_seconds", lambda _env=None: 1)

    start = {
        "schema": "subactor.duplex/stt-open/v1",
        "rate": 16000,
        "consent": True,
        "format": "s16le-mono",
        "epoch": 11,
    }
    with contextlib.closing(Hub()) as hub, contextlib.closing(Archive(":memory:")) as arc:
        client = TestClient(app_for(Registry(), arc, hub))
        with client.websocket_connect(
            "ws://127.0.0.1:8045/studio/media/speech",
            headers={"origin": ORIGIN},
            subprotocols=["duplex.audio.v1"],
        ) as ws:
            ws.send_json(start)
            assert ws.receive_json()["kind"] == "ready"
            ws.send_bytes((1).to_bytes(4, "big") + bytes(speech.CHUNK))
            reply = ws.receive_json()
            assert reply["kind"] == "partial"
            time.sleep(1.05)
            ws.send_bytes((2).to_bytes(4, "big") + bytes(speech.CHUNK))
            reply2 = ws.receive_json()
            assert reply2["kind"] == "partial"
            final_msg = ws.receive_json()
            assert final_msg["kind"] == "final"
            assert final_msg["text"] == "final-at-limit"

        # Immediately opening a new resumed session MUST succeed (no 1013 STT_BUSY).
        with client.websocket_connect(
            "ws://127.0.0.1:8045/studio/media/speech",
            headers={"origin": ORIGIN},
            subprotocols=["duplex.audio.v1"],
        ) as ws:
            ws.send_json({**start, "epoch": 12})
            assert ws.receive_json()["kind"] == "ready"
            ws.send_json({"schema": "subactor.duplex/stt-close/v1", "epoch": 12})
            assert ws.receive_json()["kind"] == "final"


async def test_media_html_and_css_include_resume_and_gap_marker(monkeypatch):
    monkeypatch.setenv("DUPLEX_MEDIA", "1")
    with contextlib.closing(Hub()) as hub, contextlib.closing(Archive(":memory:")) as arc:
        app = app_for(Registry(), arc, hub)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url=ORIGIN
        ) as c:
            html = (await c.get("/studio/media")).text
            css = (await c.get("/studio/media.css")).text
    assert '<button id="resume" hidden>Wznów sesję</button>' in html
    assert '#transcript[data-gap="1"]' in css


def test_sleep_offline_gap_marker_and_resume_in_media_js():
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    media_js = ROOT / "studio/ui/media.js"
    script = f"""
const fs = require("fs");
const vm = require("vm");
const assert = require("node:assert/strict");

const winListeners = {{}};
const docListeners = {{}};
const dom = {{}};
const makeEl = (id) => ({{
  id, value: "", checked: false, disabled: false, hidden: id === "resume",
  textContent: "", attrs: {{}},
  setAttribute(k, v) {{ this.attrs[k] = v; }},
}});
for (const k of [
  "camera","mic","ocr","hog","facing","cameraDevice","micDevice",
  "real","lab","pause","stop","resume","screen","capture","health","stats",
  "vision","regions","focus","readout","stable","meter","asr","transcript",
  "score","timing","finish","clear","analyze","pdf","file","page","docstate",
  "fields","document","status",
]) dom[k] = makeEl(k);

let tracksStopped = 0;
let wsClosed = 0;
let getUserMediaCalls = 0;
const ctx = {{
  location: {{ protocol: "http:", host: "127.0.0.1:8045" }},
  AbortController,
  AudioContext: class {{ async resume() {{}} close() {{ return Promise.resolve(); }} }},
  performance: {{ now: () => 1000 }},
  Quality: {{ sample: () => 0 }},
  window: {{ addEventListener: (ev, fn) => {{ winListeners[ev] = fn; }} }},
  document: {{
    hidden: false,
    getElementById: id => dom[id] || makeEl(id),
    addEventListener: (ev, fn) => {{ docListeners[ev] = fn; }},
  }},
  navigator: {{
    mediaDevices: {{
      addEventListener() {{}},
      getUserMedia: async (constraints) => {{
        getUserMediaCalls++;
        return {{
          getTracks: () => [{{ kind: "video", stop() {{ tracksStopped++; }} }}, {{ kind: "audio", stop() {{ tracksStopped++; }} }}],
          getAudioTracks: () => [{{ kind: "audio", stop() {{ tracksStopped++; }} }}],
        }};
      }},
    }},
  }},
  setTimeout: () => 1,
  clearTimeout: () => {{}},
  setInterval: () => 1,
  clearInterval: () => {{}},
  console,
}};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync({str(media_js)!r}, "utf8"), ctx);

function seedActive(text) {{
  dom.facing.value = "environment";
  dom.cameraDevice.value = "cam-rear";
  dom.micDevice.value = "mic-headset";
  vm.runInContext(`active = {{
    id: 5, demo: false, video: true, mic: true, ocr: true, hog: false,
    abort: new AbortController(), peers: [], sent: new Map(),
    text: ${{JSON.stringify(text)}}, seq: 3, ack: 3, view: 1,
    socket: {{ readyState: 1, close() {{ globalThis._wsClosed(); }} }},
    src: {{
      getTracks: () => [{{ stop() {{ globalThis._stopTrack(); }} }}, {{ stop() {{ globalThis._stopTrack(); }} }}],
      getAudioTracks: () => [{{ stop() {{ globalThis._stopTrack(); }} }}],
    }},
  }}`, ctx);
}}
ctx._stopTrack = () => {{ tracksStopped++; }};
ctx._wsClosed = () => {{ wsClosed++; }};

// 1) Tab sleep releases camera & mic, closes WS, marks speech gap, reveals #resume.
seedActive("faktura numer jeden");
ctx.document.hidden = true;
docListeners.visibilitychange();
assert.equal(vm.runInContext("active", ctx), null);
assert.ok(tracksStopped >= 2, "expected camera and mic tracks stopped");
assert.equal(wsClosed, 1);
assert.equal(dom.resume.hidden, false);
assert.equal(dom.resume.disabled, false);
assert.equal(dom.transcript.attrs["data-gap"], "1");
assert.ok(dom.transcript.textContent.includes("faktura numer jeden"));
assert.ok(dom.transcript.textContent.includes("przerwa"));

// 2) Offline -> disables #resume; online -> re-enables #resume; resume restarts without reload.
tracksStopped = 0; wsClosed = 0;
seedActive("druga wypowiedź");
winListeners.offline();
assert.equal(vm.runInContext("active", ctx), null);
assert.ok(tracksStopped >= 2);
assert.equal(wsClosed, 1);
assert.equal(dom.resume.hidden, false);
assert.equal(dom.resume.disabled, true);
assert.equal(dom.transcript.attrs["data-gap"], "1");
assert.ok(dom.transcript.textContent.includes("druga wypowiedź"));

winListeners.online();
assert.equal(dom.resume.disabled, false);
assert.ok(dom.status.textContent.includes("Sieć wróciła"));

dom.resume.onclick();
assert.equal(dom.camera.checked || dom.camera.disabled, true);
assert.equal(dom.facing.value, "environment");
assert.equal(dom.cameraDevice.value, "cam-rear");
assert.equal(dom.micDevice.value, "mic-headset");
assert.equal(dom.resume.hidden, true);
assert.ok(dom.transcript.textContent.includes("druga wypowiedź"));

// 3) Clear resets resume state and gap marker.
dom.clear.onclick();
assert.equal(dom.resume.hidden, true);
assert.equal(dom.transcript.attrs["data-gap"], "0");
assert.equal(dom.transcript.textContent, "—");
"""
    res = subprocess.run([node, "-e", script], capture_output=True, text=True, check=False)
    assert res.returncode == 0, res.stderr or res.stdout
