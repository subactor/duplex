"""Explicit local start only, with one writer."""

import argparse

import uvicorn

from . import format_version
from .api import create
from .core import Hub
from .models import LocalSelector, Review
from .mqtt import Bridge
from .registry import Catalog


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("-V", "--version", action="version", version=format_version(p.prog))
    p.add_argument("--db", default="registry-v03.sqlite3")
    p.add_argument("--port", type=int, default=8018)
    p.add_argument("--grpc-port", type=int, default=50158)
    p.add_argument("--heartbeat", type=float, default=15)
    p.add_argument("--capacity", type=int, default=128)
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--selector-model")
    p.add_argument("--selector-port", type=int, default=8080)
    p.add_argument("--mqtt-port", type=int)
    p.add_argument("--mqtt-path", default="/mqtt")
    p.add_argument("--mqtt-tcp", action="store_true")
    p.add_argument("--mqtt5", action="store_true")
    p.add_argument("--catalog", nargs=3, metavar=("JSON", "META", "POLICY"))
    p.add_argument(
        "--catalog-pin",
        help="Expected SHA-256 pin of the three exact files, supplied independently",
    )
    p.add_argument("--catalog-root")
    p.add_argument("--catalog-until", type=int, help="UTC Unix seconds, exclusive")
    p.add_argument("--history-anchor", nargs=2, metavar=("JSON", "SHA256"))
    p.add_argument("--views-db")
    args = p.parse_args()
    if args.catalog and not args.catalog_pin:
        p.error("--catalog requires --catalog-pin")
    if not args.catalog and (
        args.catalog_root or args.catalog_pin or args.catalog_until is not None
    ):
        p.error("missing --catalog")
    selector = (
        LocalSelector(args.selector_model, args.selector_port) if args.selector_model else None
    )
    h = Hub(
        args.db,
        Review(selector),
        args.capacity,
        args.workers,
        args.heartbeat,
        mqtt=bool(args.mqtt_port),
        catalog=Catalog(
            *args.catalog,
            expected_pin=args.catalog_pin,
            valid_until=args.catalog_until,
            root=args.catalog_root,
        )
        if args.catalog
        else None,
    )
    vault = None
    try:
        bridge = (
            Bridge(h, args.mqtt_port, not args.mqtt_tcp, args.mqtt5, args.mqtt_path)
            if args.mqtt_port
            else None
        )
        if args.history_anchor:
            from .contract import parse
            from .proof import require_anchor
            from .registry import load

            source, pin = args.history_anchor
            require_anchor(h, parse(load(source)), pin)
        if args.views_db:
            from .artifacts import Vault

            vault = Vault(args.views_db)
        uvicorn.run(
            create(h, args.grpc_port, bridge, vault),
            host="127.0.0.1",
            port=args.port,
            proxy_headers=False,
            ws_max_size=262144,
            access_log=False,
        )
    finally:
        if vault:
            vault.close()
        h.close()


if __name__ == "__main__":
    main()
