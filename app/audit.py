"""JSON-lines audit log.

Records who called which tool and the outcome. Never records raw API keys or document text.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from app import config

MAX_QUERY_CHARS = 300


class AuditLog:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or config.AUDIT_LOG_FILE

    def record(
        self,
        *,
        tool: str,
        outcome: str,
        team: str | None = None,
        key_id: str | None = None,
        query: str | None = None,
    ) -> None:
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "team": team,
            "key_id": key_id,
            "tool": tool,
            "query": (query or "")[:MAX_QUERY_CHARS],
            "outcome": outcome,
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
