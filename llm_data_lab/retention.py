"""Local experiment retention API. Does not train or update any hosted LLM."""
from pathlib import Path
import sqlite3, json
DEFAULT_DB = Path(__file__).with_name("retention.sqlite")
def list_experiments(db_path=DEFAULT_DB):
    with sqlite3.connect(db_path) as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute("SELECT * FROM experiments ORDER BY created_utc DESC")]
def get_experiment(experiment_id, db_path=DEFAULT_DB):
    with sqlite3.connect(db_path) as con:
        con.row_factory = sqlite3.Row
        row = con.execute("SELECT * FROM experiments WHERE experiment_id=?", (experiment_id,)).fetchone()
        return dict(row) if row else None
def export_catalog(output_path=None, db_path=DEFAULT_DB):
    output_path = Path(output_path or Path(__file__).with_name("catalog.json"))
    output_path.write_text(json.dumps(list_experiments(db_path), indent=2))
    return output_path
