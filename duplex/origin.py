"""Configured HTTPS/WSS origin, host, and trusted proxy policy (DUPLEX-010)."""
from __future__ import annotations

import ipaddress
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from urllib.parse import urlsplit

LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1"})
_LOOPBACK_HOST_RE = re.compile(r"(?:127\.0\.0\.1|localhost)(?::([1-9][0-9]{0,4}))?")

IPNetwork = ipaddress.IPv4Network | ipaddress.IPv6Network


def _format_netloc(hostname: str, port: int | None, scheme: str) -> str:
    host = f"[{hostname}]" if ":" in hostname else hostname
    default_port = 443 if scheme == "https" else 80
    if port is None or port == default_port:
        return host
    return f"{host}:{port}"


def _parse_origin(raw: str) -> tuple[str, str, str]:
    """Return (scheme, hostname, normalized_origin) or raise ValueError."""
    value = raw.strip()
    if not value or "*" in value or "@" in value or any(ch.isspace() for ch in value):
        raise ValueError("INVALID_ORIGIN")
    parts = urlsplit(value)
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https"):
        raise ValueError("INVALID_ORIGIN_SCHEME")
    if parts.path not in ("", "/") or parts.query or parts.fragment:
        raise ValueError("INVALID_ORIGIN_PATH")
    if parts.username is not None or parts.password is not None or not parts.hostname:
        raise ValueError("INVALID_ORIGIN_HOST")
    try:
        port = parts.port
    except ValueError as exc:
        raise ValueError("INVALID_ORIGIN_PORT") from exc
    if port is not None and not (1 <= port <= 65535):
        raise ValueError("INVALID_ORIGIN_PORT")
    hostname = parts.hostname.lower()
    host_port = _format_netloc(hostname, port, scheme)
    return scheme, hostname, f"{scheme}://{host_port}"


def _parse_host(raw: str, scheme: str) -> tuple[str, str] | None:
    """Return (hostname, normalized_host_port) for a Host header value, or None."""
    value = raw.strip()
    if not value or "@" in value or "/" in value or "?" in value or "#" in value or any(ch.isspace() for ch in value):
        return None
    parts = urlsplit(f"{scheme}://{value}")
    if not parts.hostname or parts.username is not None or parts.password is not None:
        return None
    try:
        port = parts.port
    except ValueError:
        return None
    if port is not None and not (1 <= port <= 65535):
        return None
    hostname = parts.hostname.lower()
    return hostname, _format_netloc(hostname, port, scheme)


def _parse_bool(raw: str | None, default: bool = True) -> bool:
    if raw is None or raw.strip() == "":
        return default
    value = raw.strip().lower()
    if value in ("1", "true", "yes"):
        return True
    if value in ("0", "false", "no"):
        return False
    raise ValueError("INVALID_BOOL_ENV")


def _parse_allowed_origins(raw: str | None) -> tuple[tuple[str, ...], tuple[str, ...]]:
    if not raw or not raw.strip():
        return (), ()
    origins: list[str] = []
    hosts: list[str] = []
    for item in raw.split(","):
        if not item.strip():
            continue
        scheme, hostname, norm = _parse_origin(item)
        if scheme == "http" and hostname not in LOOPBACK_HOSTS:
            raise ValueError("INSECURE_ORIGIN")
        if norm not in origins:
            origins.append(norm)
        if hostname not in hosts:
            hosts.append(hostname)
    return tuple(origins), tuple(hosts)


def _parse_trusted_proxies(raw: str | None) -> tuple[tuple[str, ...], tuple[IPNetwork, ...]]:
    if not raw or not raw.strip():
        return (), ()
    specs: list[str] = []
    nets: list[IPNetwork] = []
    for item in raw.split(","):
        spec = item.strip()
        if not spec:
            continue
        if "*" in spec:
            raise ValueError("INVALID_TRUSTED_PROXY")
        try:
            net = ipaddress.ip_network(spec, strict=False)
        except ValueError as exc:
            raise ValueError("INVALID_TRUSTED_PROXY") from exc
        if spec not in specs:
            specs.append(spec)
            nets.append(net)
    return tuple(specs), tuple(nets)


@dataclass(frozen=True)
class OriginPolicy:
    """Immutable host/origin/proxy policy built from environment or explicit args."""

    allowed_origins: tuple[str, ...] = ()
    allowed_hosts_extra: tuple[str, ...] = ()
    trusted_proxy_specs: tuple[str, ...] = ()
    trusted_proxies: tuple[IPNetwork, ...] = ()
    allow_localhost: bool = True

    def __post_init__(self) -> None:
        if not self.allow_localhost and not self.allowed_hosts_extra:
            raise ValueError("NO_ALLOWED_HOSTS")

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> OriginPolicy:
        source = os.environ if env is None else env
        allow_localhost = _parse_bool(source.get("DUPLEX_ALLOW_LOCALHOST"), default=True)
        origins, extra_hosts = _parse_allowed_origins(source.get("DUPLEX_ALLOWED_ORIGINS"))
        proxy_specs, proxy_nets = _parse_trusted_proxies(source.get("DUPLEX_TRUSTED_PROXIES"))
        return cls(
            allowed_origins=origins,
            allowed_hosts_extra=extra_hosts,
            trusted_proxy_specs=proxy_specs,
            trusted_proxies=proxy_nets,
            allow_localhost=allow_localhost,
        )

    @property
    def trusted_hosts(self) -> tuple[str, ...]:
        hosts: list[str] = []
        if self.allow_localhost:
            hosts.extend(["localhost", "127.0.0.1", "testserver"])
        for host in self.allowed_hosts_extra:
            if host not in hosts:
                hosts.append(host)
        return tuple(hosts)

    @property
    def proxy_headers(self) -> bool:
        return bool(self.trusted_proxies)

    @property
    def forwarded_allow_ips(self) -> str | None:
        if not self.trusted_proxy_specs:
            return None
        return ",".join(self.trusted_proxy_specs)

    def is_trusted_proxy(self, client_host: str | None) -> bool:
        if not client_host or not self.trusted_proxies:
            return False
        try:
            addr = ipaddress.ip_address(client_host)
        except ValueError:
            return False
        return any(addr in net for net in self.trusted_proxies)

    def effective_scheme(
        self,
        raw_scheme: str,
        headers: Mapping[str, str],
        client_host: str | None = None,
    ) -> str:
        base = "https" if (raw_scheme or "").lower() in ("https", "wss") else "http"
        if self.is_trusted_proxy(client_host):
            forwarded = (headers.get("x-forwarded-proto") or "").split(",", 1)[0].strip().lower()
            if forwarded in ("http", "https"):
                return forwarded
        return base

    def effective_host(
        self,
        headers: Mapping[str, str],
        client_host: str | None = None,
    ) -> str:
        if self.is_trusted_proxy(client_host):
            forwarded = (headers.get("x-forwarded-host") or "").split(",", 1)[0].strip()
            if forwarded:
                return forwarded
        return (headers.get("host") or "").strip()

    def origin_allowed(
        self,
        headers: Mapping[str, str],
        raw_scheme: str = "http",
        client_host: str | None = None,
        *,
        require_origin: bool = False,
    ) -> bool:
        origin_raw = (headers.get("origin") or "").strip()
        if not origin_raw:
            return not require_origin
        try:
            origin_scheme, _origin_host, origin_norm = _parse_origin(origin_raw)
        except ValueError:
            return False
        eff_scheme = self.effective_scheme(raw_scheme, headers, client_host)
        parsed_host = _parse_host(self.effective_host(headers, client_host), eff_scheme)
        if parsed_host is None:
            return False
        eff_hostname, eff_host_port = parsed_host
        expected = f"{eff_scheme}://{eff_host_port}"
        if origin_scheme != eff_scheme or origin_norm != expected:
            return False
        if self.allow_localhost and eff_scheme == "http" and eff_hostname in LOOPBACK_HOSTS:
            return True
        return origin_norm in self.allowed_origins

    def ws_connect_sources(
        self,
        headers: Mapping[str, str],
        raw_scheme: str = "http",
        client_host: str | None = None,
    ) -> str:
        eff_scheme = self.effective_scheme(raw_scheme, headers, client_host)
        eff_host = self.effective_host(headers, client_host)
        if self.allow_localhost and eff_scheme == "http":
            match = _LOOPBACK_HOST_RE.fullmatch(eff_host)
            if match:
                port = match.group(1) if match.group(1) and int(match.group(1)) <= 65535 else "8045"
                return f"ws://127.0.0.1:{port} ws://localhost:{port}"
        parsed_host = _parse_host(eff_host, eff_scheme)
        if parsed_host is None:
            return ""
        _eff_hostname, eff_host_port = parsed_host
        candidate = f"{eff_scheme}://{eff_host_port}"
        if candidate in self.allowed_origins:
            ws_scheme = "wss" if eff_scheme == "https" else "ws"
            return f"{ws_scheme}://{eff_host_port}"
        return ""
