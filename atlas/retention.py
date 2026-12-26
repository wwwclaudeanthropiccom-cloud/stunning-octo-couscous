"""Small SQLite-backed retention/query interface for Atlas experiment metadata."""
from pathlib import Path
import json, sqlite3
ROOT=Path(__file__).resolve().parents[1]
DB=ROOT/"atlas/retention.sqlite3"

def list_experiments():
    if not DB.exists(): return []
    with sqlite3.connect(DB) as con:
        con.row_factory=sqlite3.Row
        rows=con.execute("SELECT * FROM experiments ORDER BY dataset").fetchall()
    return [{**dict(r),"metrics":json.loads(r["metrics_json"])} for r in rows]
