"""JSONL audit logging with serialized writes between async tasks."""
from __future__ import annotations

from pathlib import Path
import asyncio
import json
import time
from datetime import datetime, timezone


class AuditLogger:
    def __init__(self, log_path: str | Path = "logs"):
        # log_path 는 로그 '폴더', 실제 로그 '파일' 경로는 아래 log_file 속성
        self.log_path = Path(log_path)
        self.log_path.mkdir(parents=True, exist_ok=True)
        self._lock = asyncio.Lock()

    @property
    def log_file(self) -> Path:
        return self.log_path / "audit.jsonl"

    def start_timer(self) -> float:
        return time.perf_counter()

    def elapsed_ms(self, start: float) -> float:
        # 초 단위를 먼저 int 로 자르면 1초 미만은 항상 0 이 된다 → ms 로 바꾼 뒤 자른다
        return int((time.perf_counter() - start) * 1000)

    async def log(self, action: str, tool_name: str,input_summary:dict,result_summary:str,success:bool, duration_ms:int) -> None:
        entry = {
            "timestamp": datetime.now().isoformat(),
            "action": action,
            "tool_name": tool_name,
            "input_summary":  input_summary,
            "result_summary": result_summary,
            "success":success,
            "duration_ms": duration_ms,
        }
        async with self._lock:
            with self.log_file.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
