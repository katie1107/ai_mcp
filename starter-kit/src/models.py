"""
Data models for the Internal Ops Assistant.
TODO (Episode 3): Complete the domain models and AppContext.
"""
from __future__ import annotations
import csv
import json
import sqlite3
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from mcp.server.mcpserver.exceptions import ToolError as MCPToolError


class ErrorCode(str, Enum):
    NOT_FOUND = "NOT_FOUND"
    INVALID_ARGUMENT = "INVALID_ARGUMENT"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    CONFLICT = "CONFLICT"
    
    # TODO (Episode 9): Add remaining error codes

class ToolError(MCPToolError):
    # mcp 2.x는 SDK의 ToolError를 상속한 예외만 메시지를 클라이언트에 전달한다.
    # 일반 Exception이면 "Error executing tool <name>"만 보이고 메시지는 숨겨진다.
    def __init__(self, code: ErrorCode, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"[{code.value}] {message}")


@dataclass
class InventoryItem:
    item_id: str
    name: str
    category: str
    quantity: int
    location: str
    status: str
    last_updated: str


# TODO (Episode 7): Define PolicyDoc dataclass
# TODO (Episode 8): Define Ticket dataclass


@dataclass
class AppContext:
    db: sqlite3.Connection
    # TODO (Episode 7): Add policies field
    # TODO (Episode 8): Add tickets_file field
    # TODO (Episode 14): Add audit_logger: AuditLogger field

    @classmethod
    def load(cls, base_dir: Path | None = None) -> "AppContext":
        base = base_dir or Path(__file__).resolve().parent.parent
        data_dir = base / "data"

        db = cls._init_db(data_dir / "inventory.csv")

        return cls(db=db)

    @staticmethod
    def _init_db(csv_path: Path) -> sqlite3.Connection:
        # TODO (Episode 5): Create in-memory SQLite DB from CSV
        db = sqlite3.connect(":memory:")
        db.row_factory = sqlite3.Row
        db.execute("""CREATE TABLE inventory (item_id TEXT PRIMARY KEY, 
                   name TEXT NOT NULL,
                   category TEXT NOT NULL, 
                   quantity INTEGER NOT NULL, 
                   location TEXT NOT NULL, 
                   status TEXT NOT NULL, last_updated TEXT NOT NULL)""")
        
        if csv_path.exists():
            with csv_path.open(newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    db.execute(
                        "INSERT OR REPLACE INTO inventory VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (
                            row["item_id"],
                            row["name"],
                            row["category"],
                            int(row["quantity"]),
                            row["location"],
                            row["status"],
                            row["last_updated"]
                        )
                    )
        return db
        

    # TODO (Episode 8): Add tickets helpers (load_tickets, next_ticket_id, append_ticket)
    def load_tickets(self) -> list[Ticket]:
        tickets: list[Ticket] = []

        return tickets
        
    def next_ticket_id(self) -> str:
        pass
        
    def append_ticket(self, ticket: Ticket) -> None:
        pass
        
