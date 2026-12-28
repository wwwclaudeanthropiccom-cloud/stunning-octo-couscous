"""Tests for the read-only SQLite query boundary."""
import sqlite3
import tempfile
import unittest
from pathlib import Path

from atlas.read_only_sql import query_read_only


class ReadOnlySqlTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "data.sqlite3"
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE records(id INTEGER PRIMARY KEY, value TEXT)")
            db.executemany("INSERT INTO records(value) VALUES(?)", [("a",), ("b",), ("c",)])

    def tearDown(self):
        self.temp.cleanup()

    def test_select_and_cte_are_allowed(self):
        result = query_read_only(self.path, "SELECT id, value FROM records ORDER BY id")
        self.assertEqual(len(result["rows"]), 3)
        cte = query_read_only(self.path, "WITH picked AS (SELECT value FROM records) SELECT * FROM picked")
        self.assertEqual(len(cte["rows"]), 3)

    def test_write_and_attach_are_blocked(self):
        with self.assertRaises(PermissionError):
            query_read_only(self.path, "DELETE FROM records")
        with self.assertRaises(PermissionError):
            query_read_only(self.path, "ATTACH DATABASE ':memory:' AS other")

    def test_multi_statement_and_pragma_are_blocked(self):
        with self.assertRaises(PermissionError):
            query_read_only(self.path, "SELECT * FROM records; DELETE FROM records")
        with self.assertRaises(PermissionError):
            query_read_only(self.path, "PRAGMA table_info(records)")

    def test_row_limit_is_enforced(self):
        result = query_read_only(self.path, "SELECT * FROM records", max_rows=2)
        self.assertEqual(len(result["rows"]), 2)
        self.assertTrue(result["truncated"])


if __name__ == "__main__":
    unittest.main()
