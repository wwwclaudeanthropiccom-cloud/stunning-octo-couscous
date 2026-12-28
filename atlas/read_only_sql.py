"""Read-only SQLite query boundary for model-assisted data access."""
from __future__ import annotations

import sqlite3
import time
from pathlib import Path
from typing import Any


_READ_ACTIONS = {
    sqlite3.SQLITE_SELECT,
    sqlite3.SQLITE_READ,
    sqlite3.SQLITE_FUNCTION,
    sqlite3.SQLITE_RECURSIVE,
}


def query_read_only(
    database_path: str | Path,
    sql: str,
    *,
    max_rows: int = 100,
    max_result_chars: int = 32_000,
    timeout_seconds: float = 2.0,
) -> dict[str, Any]:
    """Run one bounded SELECT/CTE against a read-only DB connection.

    SQLite's authorizer is the enforcement layer: it rejects writes, schema
    changes, ATTACH/DETACH, PRAGMA, transactions and other operations even if
    the query text attempts to disguise them. No SQL parser regex is trusted.
    """
    if not 1 <= max_rows <= 1000:
        raise ValueError("max_rows must be between 1 and 1000")
    if not 256 <= max_result_chars <= 1_000_000:
        raise ValueError("max_result_chars must be between 256 and 1,000,000")
    if not 0.05 <= timeout_seconds <= 10:
        raise ValueError("timeout_seconds must be between 0.05 and 10")
    if not isinstance(sql, str) or not sql.strip():
        raise ValueError("sql must be a non-empty string")
    path = Path(database_path).expanduser().resolve()
    uri = path.as_uri() + "?mode=ro"
    db = sqlite3.connect(uri, uri=True, timeout=timeout_seconds)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA query_only=ON")
    deadline = time.monotonic() + timeout_seconds

    def authorize(action: int, arg1: str | None, arg2: str | None,
                  database: str | None, trigger: str | None) -> int:
        if action in _READ_ACTIONS:
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY

    db.set_authorizer(authorize)
    db.set_progress_handler(lambda: 1 if time.monotonic() >= deadline else 0, 1000)
    try:
        cursor = db.execute(sql)
        columns = [item[0] for item in (cursor.description or [])]
        rows: list[list[Any]] = []
        used = 0
        truncated = False
        for row in cursor:
            values = list(row)
            row_size = len(repr(values))
            if len(rows) >= max_rows or used + row_size > max_result_chars:
                truncated = True
                break
            rows.append(values)
            used += row_size
        return {"columns": columns, "rows": rows, "truncated": truncated}
    except sqlite3.DatabaseError as exc:
        raise PermissionError(f"read-only query rejected or failed: {exc}") from exc
    finally:
        db.close()
