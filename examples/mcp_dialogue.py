import asyncio
import json
import uuid
from pathlib import Path

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def main():
    q = json.loads(Path("examples/request.json").read_bytes())
    q["conversation_id"] = "mcp-" + uuid.uuid4().hex
    async with (
        httpx.AsyncClient(trust_env=False) as hx,
        streamable_http_client("http://127.0.0.1:8018/mcp/", http_client=hx) as (r, w, _),
        ClientSession(r, w) as session,
    ):
        print((await session.initialize()).protocolVersion)
        print((await session.call_tool("registry_submit", {"frame_json": json.dumps(q)})).content)
        print(
            (
                await session.call_tool(
                    "registry_read", {"conversation_id": q["conversation_id"], "after": 0}
                )
            ).content
        )


if __name__ == "__main__":
    asyncio.run(main())
