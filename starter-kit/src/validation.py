"""
Input validation utilities.
TODO (Episode 9): Implement validation functions.

4 core functions:
- sanitize_string(): 문자열 정리 (XSS, 제어 문자)
- validate_path(): 경로 검증 (Path Traversal)
- validate_ticket_input(): 티켓 입력 검증 (Injection)
- validate_query(): 검색어 검증 (Injection, DoS)
"""
from __future__ import annotations
import re
from enum import Enum
from pathlib import Path

from mcp.server.mcpserver.exceptions import ToolError as MCPToolError

CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
DANGEROUS_PATTERNS = [
    # SQL Injection
    re.compile(
        r"['\";].*(?:DROP|DELETE|UPDATE|"
        r"INSERT|UNION|SELECT)", re.I),

    # NoSQL (MongoDB) Injection
    re.compile(
        r"\$(?:gt|gte|lt|lte|ne|in|"
        r"nin|regex|where|expr)", re.I),

    # Prototype Pollution
    re.compile(r"__proto__", re.I),
    re.compile(r"constructor\[", re.I),

    # XSS
    re.compile(r"<script", re.I),
    re.compile(r"javascript:", re.I),
]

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
        
def sanitize_string(value: str, max_length: int = 500) -> str:
    # TODO: 1. 타입 체크
    if not isinstance(value,str):
        raise ToolError(ErrorCode.INVALID_ARGUMENT, "Input must be a string.")
    # TODO: 2. 공백 제거 (strip)
    value = value.strip()
    # TODO: 3. 제어 문자 제거 (CONTROL_CHARS)
    cleaned = CONTROL_CHARS.sub("", value).strip()
    # 제어 문자만 있던 입력("\x00")도 빈 값으로 처리되도록 정리 후에 검사
    if not cleaned:
        raise ToolError(ErrorCode.INVALID_ARGUMENT, "Input string must not be empty or whitespace.")
    # TODO: 4. 길이 제한 (max_length)
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length]
    # TODO: 5. 위험 패턴 탐지 (DANGEROUS_PATTERNS)
    for pattern in DANGEROUS_PATTERNS:
        if pattern.search(cleaned):
            raise ToolError(ErrorCode.INVALID_ARGUMENT, f"Input contains dangerous pattern: {pattern.pattern}")
    return cleaned  # 제어 문자 제거·길이 제한이 반영된 값을 돌려준다


def validate_path(user_path: str, base_dir: str):
    # Path 객체가 들어와도 문자열 검사가 되도록 변환 (Path 에는 'in' 문자열 검사가 안 됨)
    user_path = str(user_path)
    # TODO: '..' 포함 여부 검사
    if ".." in user_path:
        raise ToolError(ErrorCode.INVALID_ARGUMENT, "Path must not contain '..' to prevent directory traversal.")
    
    # TODO: null 바이트 검사
    if "\x00" in user_path:
        raise ToolError(ErrorCode.INVALID_ARGUMENT, "Path must not contain null bytes.")
    
    # TODO: Path.resolve()로 정규화
    # 상대 경로는 현재 작업 폴더가 아니라 base_dir 기준으로 해석한다 (절대 경로는 그대로 유지됨)
    user_path = Path(base_dir, user_path).resolve()
    base_dir = Path(base_dir).resolve()
    
    # TODO: base_dir 내부인지 확인
    if not user_path.is_relative_to(base_dir):
        raise ToolError(ErrorCode.INVALID_ARGUMENT, "Path must be within the base directory.")
    return user_path

def validate_ticket_input(
    title: str,
    body: str,
    priority: str = "medium",
) -> dict:
    # TODO: sanitize_string으로 title 검증 (max 200, min 3)
    title = sanitize_string(title, max_length=200)
    if len(title) < 3:
        raise ToolError(ErrorCode.INVALID_ARGUMENT, "Title must be at least 3 characters long.")

    # TODO: sanitize_string으로 body 검증 (max 2000, min 10)
    body = sanitize_string(body, max_length=2000)
    if len(body) < 10:
        raise ToolError(ErrorCode.INVALID_ARGUMENT, "Body must be at least 10 characters long.")
    
    # TODO: priority 화이트리스트 검증 (low/medium/high/critical)
    if priority not in ["low", "medium", "high", "critical"]:
        raise ToolError(ErrorCode.INVALID_ARGUMENT, "Invalid priority. Must be one of: low, medium, high, critical.")
    # TODO: 검증된 dict 반환 {"title", "body", "priority"}
    return {"title": title, "body": body, "priority": priority}


def validate_query(
    query: str,
    min_length: int = 1,
    max_length: int = 100,
) -> str:
    # TODO: sanitize_string으로 검증
    query = sanitize_string(query, max_length=max_length)
    # TODO: min_length 이상인지 확인
    if len(query) < min_length:
        raise ToolError(ErrorCode.INVALID_ARGUMENT, f"Query must be at least {min_length} characters long.")
    
    return query

#Utility  function for  sanitizing query
def  sanitize_query(query: str) -> str:
    """Sanitize the input query to prevent SQL injection and other issues."""
    # For simplicity, we can just strip leading/trailing whitespace and lower the case
    sanitized_query = re.sub(r"\s+", " ", query.strip().lower())
    if  not sanitized_query:
        raise ToolError(ErrorCode.INVALID_ARGUMENT, "Search query must not be empty or whitespace.")
    
    return sanitized_query

def validate_doc_id(doc_id: str) -> str:
    # TODO: 빈 값 검사
    stripped = doc_id.strip()
    if not stripped:
        raise ToolError(ErrorCode.INVALID_ARGUMENT, "Document ID is empty.")
    # TODO: 소문자 알파벳, 숫자, 하이픈만 허용 (1~50자)
    
    if not re.match(r"^[a-z0-9]([a-z0-9\-]{0,48}[a-z0-9])?$", stripped):
        raise ToolError(ErrorCode.INVALID_ARGUMENT, "Document ID must be 1-50 characters long, containing only lowercase letters, numbers, and hyphens.")
    # TODO: regex pattern: r'^[a-z0-9]([a-z0-9\-]{0,48}[a-z0-9])?$'
    if len(stripped) > 50:
        raise ToolError(ErrorCode.INVALID_ARGUMENT, "Document ID must not exceed 50 characters.")
    return stripped


def safe_resolve_policy_path(doc_id: str, policy_dir):
    # TODO: validate_doc_id로 입력 형식 검증 (Layer 1)
    # TODO: (policy_dir / f"{doc_id}.md").resolve() 경로 생성
    # TODO: resolved 경로가 policy_dir 내부인지 확인 (Layer 2)
    pass
