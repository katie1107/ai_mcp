"""
Internal Ops Assistant — MCP Server (Starter Kit)

TODO (Episode 4): Wire together tools, resources, and prompts.
"""
from __future__ import annotations
import argparse
from contextlib import asynccontextmanager
from mcp.server.mcpserver import MCPServer

from src.models import AppContext


@asynccontextmanager
async def app_lifespan(server: MCPServer):
    ctx = AppContext.load()
    try:
        yield {"app": ctx}
    finally:
        ctx.db.close()


mcp = MCPServer("internal-ops-assistant", 
              instructions=(
                  "사내 it 운영을 돕는 어시스턴트입니다."
                  "재고 조회, 정책 검색,  티켓 생성 기능을  제공합니다."
              ),lifespan=app_lifespan)

@mcp.tool()
def hello(name: str) -> str:
    """A simple hello world tool."""
    return f"Hello, {name}!!"

# TODO (Episode 5): Register lookup_inventory tool
from src.tools.lookup_inventory import register as _reg_lookup_inventory
#mcp 초기화 후
_reg_lookup_inventory(mcp)

# TODO (Episode 7): Register search_policy tool
from src.tools.search_policy import register as _reg_search_policy
_reg_search_policy(mcp)

# TODO (Episode 8): Register create_ticket tool
from  src.tools.create_ticket import register as _reg_create_ticket
_reg_create_ticket(mcp)

from src.resources.policy import register as _reg_policy_resources
_reg_policy_resources(mcp)
# TODO (Episode 13): Register prompt templates


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--transport", choices=["stdio", "streamable-http"], default="stdio")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    
    if args.transport == "stdio":
        mcp.run(transport="stdio")
    elif args.transport == "streamable-http":
        mcp.run(transport="streamable-http", host=args.host, port=args.port)


if __name__ == "__main__":
    main()
