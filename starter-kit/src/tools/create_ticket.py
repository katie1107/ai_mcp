"""TODO (Episode 8): Implement ticket creation tool."""
from __future__ import annotations
import json
from mcp.server.mcpserver import Context
from src.models import Ticket,AppContext
from src.validation import validate_ticket_input, ToolError, ErrorCode
import datetime

def normalize_text(text: str) -> str:
    """모든 공백(띄어쓰기, 탭, 줄바꿈)을 제거해 띄어쓰기 차이를 무시합니다.
    예: "컴퓨터 고장수리", "컴퓨터  고장수리", "컴퓨터 고장 수리" → "컴퓨터고장수리"
    """
    return "".join(text.split())

def generate_idempotency_key(title: str, body: str) -> str:
    """Generate a simple idempotency key based on title and description (whitespace-insensitive)."""
    import hashlib
    content = f"{normalize_text(title)}:{normalize_text(body)}"
    return hashlib.sha256(f"{content}".encode()).hexdigest()[:16]  # Use first 16 chars for brevity

def register(mcp):
    @mcp.tool()
    async def create_ticket(title: str, body: str, priority: str="medium", 
                            confirm: bool = False, 
                            ctx:Context=None
                            ) -> str:
        """Create an IT support ticket with confirmation gate.
        Uses a two-step process: first call with confirm=False
        returns a preview, then call again with confirm=True to  actually create the ticket.
        
        Supports idempotency: an idempotency key is generated from the title and body
        (whitespace-insensitive). If an existing ticket has the same key, no new ticket
        is created and a CONFLICT error is returned instead.

        Args:
            title (str): The title of the ticket (at least 3 characters).
            body (str): The detailed description of the issue (at least 10 characters).
            priority (str): The priority level of the ticket (low, medium, high, critical).
            confirm (bool): If True, actually create the ticket; if False, return a preview.
            ctx: MCP request context (injected automatically).
        Returns:
            Preview text (if confirm=False) or JSON of  the created ticket.
        """
        app: AppContext  = ctx.request_context.lifespan_context["app"]
        logger  =  app.audit_logger
        start_time = logger.start_timer()
        try:
            # TODO: Validate inputs
            validated_input = validate_ticket_input(title, body, priority)
            title = validated_input["title"]
            body = validated_input["body"]
            priority = validated_input["priority"]
            
            # TODO: Preview mode (confirm=False)
            if not confirm:
                return f"Preview: Ticket title '{title}', body: '{body}', priority '{priority}'. Ask the user for confirmation before creating the ticket. Set confirm=True to create the ticket."
            
            # TODO: Idempotency check
            idempotency_key = generate_idempotency_key(title, body)
            duplicate = False
            tickets = ctx.request_context.lifespan_context["app"].load_tickets()
            for ticket in tickets:
                # 기존 티켓은 공백 정리 전 방식으로 키가 저장돼 있을 수 있으므로,
                # 저장된 키 대신 제목/내용으로 키를 다시 계산해 비교한다.
                if generate_idempotency_key(ticket.title, ticket.body) == idempotency_key:
                    duplicate = True
                    break
            if duplicate:
                raise ToolError(ErrorCode.CONFLICT, f"Ticket already exists. Title: '{title}'")
            # TODO: Create ticket
            ticket_id = ctx.request_context.lifespan_context["app"].next_ticket_id()
            now = datetime.datetime.now().isoformat()
            ticket = Ticket(ticket_id=ticket_id, title=title, body=body, priority=priority, status="open", created_at=now, idempotency_key=idempotency_key)
            ctx.request_context.lifespan_context["app"].append_ticket(ticket)
            
            await logger.log(
                action="tool_success",
                tool_name  ="create_ticket",
                input_summary={'title':title,'priority':priority},
                result_summary=f"Created ticket {ticket_id}",
                success = True,
                duration_ms = logger.elapsed_ms(start_time)
            )
            return json.dumps(ticket.__dict__, ensure_ascii=False, indent=2)

        except Exception as  e:
            await logger.log(
                action ="tool_error",
                tool_name  ="create_ticket",
                input_summary={'title':title,'priority':priority},
                result_summary=f"Error: {e}",
                success =  False,
                duration_ms = logger.elapsed_ms(start_time)
            )
            # 로그만 남기고 삼키면 원래 에러(CONFLICT 등)가 클라이언트에 전달되지 않는다
            raise
