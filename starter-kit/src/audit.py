"""JSONL audit logging with serialized writes between async tasks."""
from __future__ import annotations

from pathlib import Path
import asyncio
import json
import time
from datetime import datetime, timezone


class AuditLogger:
    def __init__(self, log_dir: str | Path = "logs"):
        self._log_dir = Path(log_dir)
        self._log_dir.mkdir(parents=True, exist_ok=True)
        self._lock = asyncio.Lock()

    @property
    def log_path(self) -> Path:
        return self._log_dir / "audit.jsonl"

    def start_timer(self) -> float:
        return time.perf_counter()

    def elapsed_ms(self, start: float) -> float:
        return (time.perf_counter() - start) * 1000

    async def log(self, action: str, tool_name: str, **kwargs) -> None:
        entry = {
            **kwargs,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "action": action,
            "tool_name": tool_name,
        }
        async with self._lock:
            with self.log_path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(entry, ensure_ascii=False) + "\n")
