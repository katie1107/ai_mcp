"""
Internal Ops Assistant — MCP Server (Starter Kit)

TODO (Episode 4): Wire together tools, resources, and prompts.
"""
from __future__ import annotations
import argparse
import sys
from contextlib import asynccontextmanager
from mcp.server.mcpserver import MCPServer

from src.models import AppContext
from datetime import datetime
import json

# mcp 2.x는 URI 변수가 없는 정적 리소스(예: policy://index)에 Context를 주입하지 않는다.
# 그런 리소스도 lifespan 데이터에 접근할 수 있도록 현재 AppContext를 여기 보관한다.
_app: AppContext | None = None


def get_app() -> AppContext:
    if _app is None:
        raise RuntimeError("AppContext is not loaded: server lifespan has not started.")
    return _app


@asynccontextmanager
async def app_lifespan(server: MCPServer):
    global _app
    # stdio 모드에서 stdout 은 MCP JSON 메시지 전용 통로 → 디버그 출력은 반드시 stderr 로
    print("server start", file=sys.stderr)
    ctx = AppContext.load()
    _app = ctx
    try:
        yield {"app": ctx}
    finally:
        _app = None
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

def demo_resource(mcp):
    @mcp.resource("time://now")
    async def get_current_time() ->str:
        return datetime.now().isoformat()
    
    @mcp.resource("server://info",mime_type="application/json")
    def server_info() ->str:
        info = {
            "name": "Acme Internal Ops Assistant","version": "1.0.0"}
        return json.dumps(info,ensure_ascii=False,indent=2)
    
demo_resource(mcp)

# TODO (Episode 7): Register search_policy tool
from src.tools.search_policy import register as _reg_search_policy
_reg_search_policy(mcp)

# TODO (Episode 8): Register create_ticket tool
from src.tools.create_ticket import register as _reg_create_ticket
_reg_create_ticket(mcp)

def demo_resources(mcp):
    @mcp.resource("time://now")
    async def get_current_time() -> str:
        return datetime.now().isoformat()
    
    @mcp.resource("server://info", mime_type="application/json")
    def server_info() -> str:
        info = {
            "name": "Acme Internal Ops Assistant",
            "version": "1.0.0"
        }
        return json.dumps(info, ensure_ascii=False, indent=2)

from src.resources.policy import register as _reg_policy_resources
_reg_policy_resources(mcp, get_app)
# TODO (Episode 13): Register prompt templates
from src.prompts.templates import register as _reg_prompt_templates
_reg_prompt_templates(mcp)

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
