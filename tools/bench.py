"""In-process benchmark on synthetic documents, no socket or LLM."""

import argparse
import asyncio
import json
import math
import platform
import statistics
import tempfile
import time
from pathlib import Path

from duplex.core import Hub

ROOT = Path(__file__).resolve().parents[1]


def summary(values):
    return {
        f"p{p}_ms": round(sorted(values)[math.ceil(len(values) * p / 100) - 1], 3)
        for p in (50, 95, 99)
    }


async def bench(n):
    frame = json.loads((ROOT / "examples/request.json").read_bytes())
    report = []
    for f in sorted((ROOT / "profile/fixtures").glob("*-4*.md")):
        with tempfile.TemporaryDirectory() as temp:
            h = Hub(Path(temp) / "bench.db")
            frame["document"] = f.read_text(encoding="utf8")
            ack = []
            total = []
            async with h.running():
                for i in range(n + 3):
                    frame["message_id"] = "sample" + str(i)
                    start = time.perf_counter()
                    h.submit(frame)
                    elapsed = time.perf_counter()
                    r = await h.wait(frame["conversation_id"], frame["message_id"])
                    end = time.perf_counter()
                    assert r["document"]["reason"] == "NATIVE_FAILURE"
                    if i >= 3:
                        ack.append(1000 * (elapsed - start))
                        total.append(1000 * (end - start))
            h.close()
            report.append(
                {
                    "file": f.name,
                    "bytes": f.stat().st_size,
                    "count": n,
                    "commit": summary(ack),
                    "in_process": summary(total),
                    "serial_cases_s": round(1000 / statistics.mean(total), 1),
                }
            )
    print(
        json.dumps(
            {
                "python": platform.python_version(),
                "scope": "synthetic, sequential, rules, SQLite WAL FULL, no network or LLM, 3 warm-ups per file",
                "samples": report,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--n", type=int, default=50)
    n = p.parse_args().n
    if not 1 <= n <= 1000:
        p.error("use 1..1000")
    asyncio.run(bench(n))
