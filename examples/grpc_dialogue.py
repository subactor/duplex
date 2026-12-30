import asyncio
import json
import uuid
from pathlib import Path

import grpc

from duplex import rpc
from duplex.contract import encode, parse


async def main():
    q = json.loads(Path("examples/request.json").read_bytes())
    q["conversation_id"] = "rpc-" + uuid.uuid4().hex
    async with grpc.aio.insecure_channel("127.0.0.1:50158") as channel, asyncio.timeout(20):
        call = rpc.client(channel)()
        await call.write(encode({"conversation_id": q["conversation_id"], "after": 0}).encode())
        await call.write(encode(q).encode())
        await call.done_writing()
        async for part in call:
            row = parse(part)
            print(row["type"], row.get("seq"), row.get("document", {}).get("classification"))


if __name__ == "__main__":
    asyncio.run(main())
