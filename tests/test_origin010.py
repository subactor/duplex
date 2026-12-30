"""Tests for configured HTTPS/WSS origin, host, and trusted proxy policy (DUPLEX-010)."""
from __future__ import annotations

import contextlib
import shutil
import subprocess
from pathlib import Path

import httpx
import pytest
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from duplex.core import Hub
from duplex.origin import OriginPolicy
from studio import speech
from studio.archive import Archive
from studio.registry import Registry
from studio.server import app_for

ROOT = Path(__file__).resolve().parents[1]


class _MockRecognizer:
    def AcceptWaveform(self, _raw):
        return False

    def PartialResult(self):
        return '{"partial": "ok"}'

    def Result(self):
        return '{"text": "ok"}'

    def FinalResult(self):
        return '{"text": "ok"}'


def test_default_policy_is_localhost_only():
    policy = OriginPolicy.from_env({})
    assert policy.allow_localhost is True
    assert policy.allowed_origins == ()
    assert policy.trusted_hosts == ("localhost", "127.0.0.1", "testserver")
    assert policy.proxy_headers is False
    assert policy.forwarded_allow_ips is None
    assert policy.is_trusted_proxy("127.0.0.1") is False

    # Loopback HTTP accepted; HTTPS remote host rejected by default.
    assert policy.origin_allowed({"host": "127.0.0.1:8045", "origin": "http://127.0.0.1:8045"})
    assert not policy.origin_allowed(
        {"host": "duplex.example.com", "origin": "https://duplex.example.com"},
        raw_scheme="https",
    )
    assert (
        policy.ws_connect_sources({"host": "127.0.0.1:18945"})
        == "ws://127.0.0.1:18945 ws://localhost:18945"
    )
    assert (
        policy.ws_connect_sources({"host": "duplex.example.com"}, raw_scheme="https") == ""
    )


@pytest.mark.parametrize(
    "env",
    [
        {"DUPLEX_ALLOWED_ORIGINS": "*"},
        {"DUPLEX_ALLOWED_ORIGINS": "https://*.example.com"},
        {"DUPLEX_ALLOWED_ORIGINS": "http://duplex.example.com"},
        {"DUPLEX_ALLOWED_ORIGINS": "https://duplex.example.com/path"},
        {"DUPLEX_ALLOWED_ORIGINS": "https://duplex.example.com?a=1"},
        {"DUPLEX_ALLOWED_ORIGINS": "https://user@duplex.example.com"},
        {"DUPLEX_TRUSTED_PROXIES": "*"},
        {"DUPLEX_TRUSTED_PROXIES": "not-an-ip"},
        {"DUPLEX_ALLOW_LOCALHOST": "0"},
    ],
)
def test_invalid_policy_fails_closed(env):
    with pytest.raises(ValueError):
        OriginPolicy.from_env(env)


def test_trusted_proxy_headers_only_from_allowlisted_ip():
    policy = OriginPolicy.from_env(
        {
            "DUPLEX_ALLOWED_ORIGINS": "https://Duplex.Example.com:443/,https://alt.example.com:8443",
            "DUPLEX_TRUSTED_PROXIES": "10.0.0.10,172.18.0.0/16",
            "DUPLEX_ALLOW_LOCALHOST": "0",
        }
    )
    assert policy.allowed_origins == ("https://duplex.example.com", "https://alt.example.com:8443")
    assert policy.trusted_hosts == ("duplex.example.com", "alt.example.com")
    assert policy.proxy_headers is True
    assert policy.forwarded_allow_ips == "10.0.0.10,172.18.0.0/16"

    proxy_headers = {
        "host": "duplex.example.com",
        "origin": "https://duplex.example.com",
        "x-forwarded-proto": "https",
    }
    assert policy.origin_allowed(proxy_headers, raw_scheme="http", client_host="10.0.0.10")
    assert policy.origin_allowed(proxy_headers, raw_scheme="http", client_host="172.18.5.4")
    assert not policy.origin_allowed(proxy_headers, raw_scheme="http", client_host="203.0.113.9")
    assert not policy.origin_allowed(proxy_headers, raw_scheme="http", client_host=None)

    assert (
        policy.ws_connect_sources(proxy_headers, raw_scheme="http", client_host="10.0.0.10")
        == "wss://duplex.example.com"
    )
    assert (
        policy.ws_connect_sources(proxy_headers, raw_scheme="http", client_host="203.0.113.9")
        == ""
    )

    # X-Forwarded-Host honored only from trusted proxy.
    xfh = {
        "host": "127.0.0.1:8045",
        "x-forwarded-host": "alt.example.com:8443",
        "x-forwarded-proto": "https",
        "origin": "https://alt.example.com:8443",
    }
    assert policy.origin_allowed(xfh, raw_scheme="http", client_host="10.0.0.10")
    assert not policy.origin_allowed(xfh, raw_scheme="http", client_host="198.51.100.7")


async def test_https_proxy_and_origin_enforcement_http(monkeypatch):
    monkeypatch.setenv("DUPLEX_MEDIA", "1")
    policy = OriginPolicy.from_env(
        {
            "DUPLEX_ALLOWED_ORIGINS": "https://duplex.example.com",
            "DUPLEX_TRUSTED_PROXIES": "10.0.0.10",
        }
    )
    analyze_headers = {
        "content-type": "application/pdf",
        "origin": "https://duplex.example.com",
        "x-duplex-input": "document",
        "x-duplex-consent": "once",
    }
    with contextlib.closing(Hub()) as hub, contextlib.closing(Archive(":memory:")) as arc:
        app = app_for(Registry(), arc, hub, origin_policy=policy)

        # Trusted proxy forwarding HTTPS over internal HTTP.
        trusted = httpx.ASGITransport(app=app, client=("10.0.0.10", 50000))
        async with httpx.AsyncClient(transport=trusted, base_url="http://duplex.example.com") as c:
            media_resp = await c.get("/studio/media", headers={"x-forwarded-proto": "https"})
            assert media_resp.status_code == 200
            csp = media_resp.headers["content-security-policy"]
            assert "connect-src 'self' wss://duplex.example.com" in csp
            assert "ws://" not in csp

            health = await c.get(
                "/health",
                headers={"origin": "https://duplex.example.com", "x-forwarded-proto": "https"},
            )
            assert health.status_code == 200

            # Origin check passes; bad PDF payload fails with 422 (not 403).
            bad_pdf = await c.post(
                "/studio/media/analyze",
                headers={**analyze_headers, "x-forwarded-proto": "https"},
                content=b"not-a-pdf",
            )
            assert bad_pdf.status_code == 422

            # Plaintext HTTP origin for non-loopback host is rejected.
            insecure = await c.get(
                "/health",
                headers={"origin": "http://duplex.example.com", "x-forwarded-proto": "https"},
            )
            assert insecure.status_code == 403

            # Foreign origin rejected.
            foreign = await c.get(
                "/health",
                headers={"origin": "https://evil.invalid", "x-forwarded-proto": "https"},
            )
            assert foreign.status_code == 403

        # Untrusted client spoofing X-Forwarded-Proto MUST be ignored.
        untrusted = httpx.ASGITransport(app=app, client=("203.0.113.9", 50000))
        async with httpx.AsyncClient(transport=untrusted, base_url="http://duplex.example.com") as c:
            spoof_health = await c.get(
                "/health",
                headers={"origin": "https://duplex.example.com", "x-forwarded-proto": "https"},
            )
            assert spoof_health.status_code == 403
            spoof_media = await c.get("/studio/media", headers={"x-forwarded-proto": "https"})
            assert spoof_media.status_code == 200
            assert "wss://duplex.example.com" not in spoof_media.headers["content-security-policy"]
            spoof_analyze = await c.post(
                "/studio/media/analyze",
                headers={**analyze_headers, "x-forwarded-proto": "https"},
                content=b"not-a-pdf",
            )
            assert spoof_analyze.status_code == 403

        # Direct HTTPS (TLS terminated at server) works without proxy headers.
        direct_https = httpx.ASGITransport(app=app, client=("203.0.113.9", 50000))
        async with httpx.AsyncClient(
            transport=direct_https, base_url="https://duplex.example.com"
        ) as c:
            resp = await c.get("/studio/media")
            assert resp.status_code == 200
            assert "connect-src 'self' wss://duplex.example.com" in resp.headers["content-security-policy"]
            assert (await c.get("/health", headers={"origin": "https://duplex.example.com"})).status_code == 200

        # Foreign Host header rejected by TrustedHostMiddleware.
        async with httpx.AsyncClient(
            transport=trusted, base_url="https://evil.invalid"
        ) as c:
            assert (await c.get("/health")).status_code == 400


def test_wss_websocket_origin_enforcement(monkeypatch):
    monkeypatch.setenv("DUPLEX_MEDIA", "1")
    monkeypatch.setattr(speech, "offline", _MockRecognizer)
    policy = OriginPolicy.from_env(
        {"DUPLEX_ALLOWED_ORIGINS": "https://duplex.example.com"}
    )
    start = {
        "schema": "subactor.duplex/stt-open/v1",
        "rate": 16000,
        "consent": True,
        "format": "s16le-mono",
        "epoch": 7,
    }
    with contextlib.closing(Hub()) as hub, contextlib.closing(Archive(":memory:")) as arc:
        client = TestClient(
            app_for(Registry(), arc, hub, origin_policy=policy),
            base_url="https://duplex.example.com",
        )

        # Allowed WSS origin succeeds on both /studio/media/speech and /v1/ws.
        with client.websocket_connect(
            "wss://duplex.example.com/studio/media/speech",
            headers={"origin": "https://duplex.example.com"},
            subprotocols=["duplex.audio.v1"],
        ) as ws:
            ws.send_json(start)
            assert ws.receive_json()["kind"] == "ready"
            ws.send_json({"schema": "subactor.duplex/stt-close/v1", "epoch": 7})
            assert ws.receive_json()["kind"] == "final"

        with client.websocket_connect(
            "wss://duplex.example.com/v1/ws",
            headers={"origin": "https://duplex.example.com"},
        ):
            pass

        # Foreign and plaintext http origins rejected with close code 1008.
        for bad_origin in ("https://evil.invalid", "http://duplex.example.com"):
            with pytest.raises(WebSocketDisconnect) as exc_speech:
                with client.websocket_connect(
                    "wss://duplex.example.com/studio/media/speech",
                    headers={"origin": bad_origin},
                    subprotocols=["duplex.audio.v1"],
                ):
                    pass
            assert exc_speech.value.code == 1008

            with pytest.raises(WebSocketDisconnect) as exc_api:
                with client.websocket_connect(
                    "wss://duplex.example.com/v1/ws",
                    headers={"origin": bad_origin},
                ):
                    pass
            assert exc_api.value.code == 1008


def test_media_js_selects_wss_on_https():
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    media_js = ROOT / "studio/ui/media.js"
    script = f"""
const fs = require("fs");
const vm = require("vm");
const opened = [];
class FakeWS {{
  constructor(url, proto) {{
    opened.push({{ url, proto }});
    this.readyState = 0;
  }}
  close() {{}}
}}
const ctx = {{
  location: {{ protocol: "https:", host: "duplex.example.com" }},
  window: {{ addEventListener() {{}} }},
  WebSocket: FakeWS,
  document: {{ getElementById: () => ({{ textContent: "", setAttribute() {{}}, addEventListener() {{}}, disabled: false, checked: false, hidden: false }}) }},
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
ctx.speech({{ id: 1, seq: 0, ack: 0, text: "" }});
if (opened.length !== 1 || opened[0].url !== "wss://duplex.example.com/studio/media/speech") {{
  console.error("unexpected ws url:", opened);
  process.exit(1);
}}
"""
    res = subprocess.run([node, "-e", script], capture_output=True, text=True, check=False)
    assert res.returncode == 0, res.stderr or res.stdout
