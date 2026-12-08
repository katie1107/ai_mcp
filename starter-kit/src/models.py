"""
Data models for the Internal Ops Assistant.
TODO (Episode 3): Complete the domain models and AppContext.
"""
from __future__ import annotations
import csv
import json
import sqlite3
import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from src.audit import AuditLogger

from mcp.server.mcpserver.exceptions import ToolError as MCPToolError
# 주의: src.validation 은 이 모듈의 ErrorCode/ToolError 를 import 하므로,
# 여기서 모듈 최상단에 import 하면 순환 import 가 된다 → 사용하는 메서드 안에서 import 한다.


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
@dataclass
class PolicyDoc:
    doc_id: str
    title: str
    path: Path
    tags: list[str] = field(default_factory=list)
    
# TODO (Episode 8): Define Ticket dataclass
@dataclass
class Ticket:
    ticket_id: str
    title: str    
    priority: str
    body: str
    status: str
    created_at: str
    idempotency_key: str | None = None
    assigned_to: str | None = None

@dataclass
class AppContext:
    db: sqlite3.Connection
    # TODO (Episode 7): Add policies field
    policies: list[PolicyDoc]
    # TODO (Episode 8): Add tickets_file field
    tickets_file: Path 
    audit_logger: AuditLogger = field(default_factory=AuditLogger)

    @classmethod
    def load(cls, base_dir: Path | None = None) -> "AppContext":
        from src.validation import validate_path

        base = base_dir or Path(__file__).resolve().parent.parent
        data_dir = base / "data"
        # base_dir 는 None 일 수 있으므로 실제 기준 경로(base)로 검증한다
        data_dir = validate_path(str(data_dir), str(base))

        db = cls._init_db(data_dir / "inventory.csv")
        # for policy search
        policies = cls._init_policies(data_dir / "policies")
        # for ticket management
        tickets_file = data_dir / "tickets"/ "tickets.jsonl"
        tickets_file.parent.mkdir(parents=True, exist_ok=True)

        return cls(
            db=db, policies=policies, tickets_file=tickets_file,
            audit_logger=AuditLogger(base / "logs"),
        )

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
    @staticmethod
    def _init_policies(policies_dir: Path) -> list[PolicyDoc]:
        from src.validation import validate_doc_id

        docs: list[PolicyDoc] = []
        if not policies_dir.exists() or not policies_dir.is_dir():
            return docs
        for md_file in sorted(policies_dir.glob("*.md")):
            doc_id = md_file.stem
            validated_doc_id  = validate_doc_id(doc_id)
            title = validated_doc_id.replace("-", " ").title()
            tags: list[str] = []
            text = md_file.read_text(encoding="utf-8")
            fm_match = re.search(r"^---\s*\n(.*?)\n---", text, re.DOTALL)
            if fm_match:
                for line in fm_match.group(1).splitlines():
                    if line.startswith("title:"):
                        title = line.split(":",1)[1].strip()
                        
                    if line.startswith("tags:"):
                        raw = line.split(":",1)[1].strip().strip("[]")
                        tags = [t.strip() for t in raw.split(",")]
            docs.append(PolicyDoc(doc_id=doc_id, title=title, path=md_file, tags=tags))
        return docs    

    # TODO (Episode 8): Add tickets helpers (load_tickets, next_ticket_id, append_ticket)
    def load_tickets(self) -> list[Ticket]:
        tickets: list[Ticket] = []
        if not self.tickets_file.exists():
            return tickets
        for line in self.tickets_file.read_text(encoding="utf-8").splitlines():
            if  line.strip():
                d = json.loads(line)
                tickets.append(Ticket(**d))
                
        return tickets

    def next_ticket_id(self) -> str:
        tickets = self.load_tickets()
        if not tickets:
            return "TKT-001"
        nums = [int(t.ticket_id.split("-")[1]) for t in tickets]
        next_num  = max(nums)+1
        return f"TKT-{next_num:03d}"

    def append_ticket(self, ticket: Ticket) -> None:
        with  self.tickets_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(ticket.__dict__, ensure_ascii=False) + "\n")
        
        
