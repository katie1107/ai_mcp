"""TODO (Episode 5-6): Implement inventory lookup tool."""
from __future__ import annotations
from mcp.server.mcpserver import Context
import json
from src.validation import sanitize_query

MAX_RESULTS = 10


def register(mcp):
    @mcp.tool()
    async def lookup_inventory(query: str, ctx: Context) -> str:
        """Search IT inventory by keyword. Returns matching equipment items.
        
        Args:
            query (str): The search term to match against item name or category.
            ctx: MCP request context (injected automatically).
        """
        # TODO: Get AppContext from ctx
        app = ctx.request_context.lifespan_context["app"]
        logger = app.audit_logger
        start_time = logger.start_timer()
        try:
            # TODO: Sanitize query (Episode 06)
            sanitized  =  sanitize_query(query)
            
            # TODO: validate_query로 입력 검증 (Episode 09)
            # TODO: Build SQL LIKE query and execute on app.db
            like_pattern = f"%{sanitized}%"
            rows = app.db.execute(
                """SELECT * FROM inventory WHERE LOWER(name) LIKE ? 
                OR LOWER(category) LIKE ? 
                LIMIT ?""",
                (like_pattern, like_pattern, MAX_RESULTS),
            ).fetchall()
            if not rows:
                return f"No items found matching '{sanitized}'"
            
            result=json.dumps([dict(row) for row in rows], ensure_ascii=False,  
                          indent=2)
            await logger.log(
                action="tool_success",
                tool_name  ="lookup_inventory",
                input_summary={'query':query},
                result_summary=str(result)[:50],
                success = True,
                duration_ms = logger.elapsed_ms(start_time)
            )
            return result
        
        except Exception as e:
            await logger.log(
                action="tool_error",
                tool_name  ="lookup_inventory",
                input_summary={'query':query},
                result_summary=f"Error: {e}",
                success = False,
                duration_ms = logger.elapsed_ms(start_time)
            )
            raise e
        # TODO: Convert rows to JSON with [dict(row) for row in rows]
        # TODO: Add audit logging (Episode 14)
        return "Not implemented yet"
