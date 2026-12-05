"""TODO (Episode 5-6): Implement inventory lookup tool."""
from __future__ import annotations
from mcp.server.mcpserver import Context
import json
import re
from src.models import ErrorCode, ToolError

MAX_RESULTS = 10

#Utility  function for  sanitizing query
def  sanitize_query(query: str) -> str:
    """Sanitize the input query to prevent SQL injection and other issues."""
    # For simplicity, we can just strip leading/trailing whitespace and lower the case
    sanitized_query = re.sub(r"\s+", " ", query.strip().lower())
    if  not sanitized_query:
        raise ToolError(ErrorCode.INVALID_ARGUMENT, "Search query must not be empty or whitespace.")
    
    return sanitized_query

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
            return f"No items found matching '{query}'"
        return json.dumps([dict(row) for row in rows], ensure_ascii=False,  
                          indent=2)
        
        # TODO: Convert rows to JSON with [dict(row) for row in rows]
        # TODO: Add audit logging (Episode 14)
        return "Not implemented yet"
