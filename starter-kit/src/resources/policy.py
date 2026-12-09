"""TODO (Episode 11-12): Implement policy resources."""
from __future__ import annotations
import json
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ResourceNotFoundError
from src.validation import validate_doc_id

def register(mcp, get_app):
    # TODO: @mcp.resource("policy://index", mime_type="application/json")
    #       AppContext에서 policies 목록 가져오기
    #       JSON 반환: [{"doc_id", "title", "tags"}, ...]
    @mcp.resource("policy://index", mime_type="application/json")
    async def policy_index() -> str:
        # URI 변수가 없는 정적 리소스라 Context 를 받을 수 없다 → server.py 의 get_app() 사용
        app = get_app()
        index = [
            {"doc_id": p.doc_id,
             "title": p.title,
             "tags": p.tags} for p in app.policies
        ]
        return json.dumps(index, ensure_ascii=False, indent=2)

    # TODO: @mcp.resource("policy://{doc_id}", mime_type="application/json")
    #       validate_doc_id로 보안 검증 (Episode 12)
    #       JSON 반환: {"doc_id", "title", "content"}
    @mcp.resource("policy://{doc_id}", mime_type="application/json")
    async def policy_detail(doc_id: str, ctx: Context) -> str:
        # 템플릿 리소스는 tool 처럼 Context 를 주입받을 수 있다
        app = ctx.request_context.lifespan_context["app"]
        doc_id  = validate_doc_id(doc_id)
        policy = next((p for p in app.policies if p.doc_id == doc_id), None)
        if not policy:
            # 리소스에서는 ToolError 가 아니라 ResourceError 계열을 raise 해야 메시지가 클라이언트에 전달된다
            raise ResourceNotFoundError(f"Policy '{doc_id}' not found")

        policy_detail = {
            "doc_id": policy.doc_id,
            "title": policy.title,
            "tags": policy.tags,
            "last_updated": policy.last_updated,
            "content": policy.content,
        }
        return json.dumps(policy_detail, ensure_ascii=False, indent=2)
