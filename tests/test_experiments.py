"""Tests for the read-only experiment-to-Atlas evidence connector."""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from atlas.experiments import ExperimentEvidenceConnector
from atlas.metacognition import MetacognitiveLedger
from atlas.runtime import AtlasRuntime


class ExperimentConnectorTests(unittest.TestCase):
    def sample_report(self):
        return {
            "experiment_id": "demo_rf",
            "dataset": "Demo Dataset",
            "task": "regression",
            "model": "Random Forest",
            "rows": 120,
            "features": 5,
            "target": "target",
            "dataset_sha256": "a" * 64,
            "metrics": {"test_mae": 1.25, "test_rmse": 1.7, "test_r2": 0.82},
            "limitations": "Educational baseline.",
        }

    def test_json_report_flows_into_runtime_reflection(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "report.json"
            path.write_text(json.dumps(self.sample_report()), encoding="utf-8")
            record = ExperimentEvidenceConnector.from_json_report(path)
            ledger = MetacognitiveLedger("Atlas")
            ExperimentEvidenceConnector.attach_to_ledger(record, ledger)
            runtime = AtlasRuntime(ledger)
            result = runtime.review(record.to_reflection_input())
            self.assertIn("test_r2=0.82", result.reflection["initial_conclusion"])
            self.assertEqual(result.system_snapshot["evidence_count"], 4)
            self.assertIn("SHA-256", " ".join(result.reflection["supporting_evidence"]))

    def test_runtime_convenience_method_imports_report(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "report.json"
            path.write_text(json.dumps(self.sample_report()), encoding="utf-8")
            result = AtlasRuntime(MetacognitiveLedger("Atlas")).review_experiment(str(path))
            self.assertIn("Experiment review: demo_rf", result.reflection["topic"])
            self.assertEqual(result.system_snapshot["evidence_count"], 4)

    def test_json_report_rejects_non_finite_metrics(self):
        with tempfile.TemporaryDirectory() as temp:
            report = self.sample_report()
            report["metrics"]["test_r2"] = float("nan")
            path = Path(temp) / "report.json"
            path.write_text(json.dumps(report), encoding="utf-8")
            with self.assertRaises(ValueError):
                ExperimentEvidenceConnector.from_json_report(path)

    def test_sqlite_registry_is_read_only_and_maps_metrics(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "retention.sqlite"
            with sqlite3.connect(path) as db:
                db.execute("""CREATE TABLE regression_experiments (
                    experiment_id TEXT, created_utc TEXT, dataset_name TEXT,
                    dataset_source TEXT, model_name TEXT, n_rows INTEGER,
                    n_features INTEGER, target_name TEXT, test_mae REAL,
                    test_rmse REAL, test_r2 REAL, cv_r2_mean REAL,
                    cv_r2_std REAL, dataset_sha256 TEXT, model_path TEXT,
                    report_path TEXT)""")
                db.execute("""INSERT INTO regression_experiments VALUES
                    ('demo', '2026-01-01T00:00:00Z', 'Demo', 'local.csv',
                     'Ridge', 20, 3, 'y', 0.4, 0.6, 0.8, 0.75, 0.02,
                     ?, 'models/demo.joblib', 'reports/demo.json')""", ("b" * 64,))
            records = ExperimentEvidenceConnector.from_sqlite(path)
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0].metrics["test_r2"], 0.8)
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM regression_experiments").fetchone()[0], 1)

    def test_runtime_reviews_all_sqlite_registry_rows(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "retention.sqlite"
            with sqlite3.connect(path) as db:
                db.execute("""CREATE TABLE regression_experiments (
                    experiment_id TEXT, created_utc TEXT, dataset_name TEXT,
                    dataset_source TEXT, model_name TEXT, n_rows INTEGER,
                    n_features INTEGER, target_name TEXT, test_mae REAL,
                    test_rmse REAL, test_r2 REAL, cv_r2_mean REAL,
                    cv_r2_std REAL, dataset_sha256 TEXT, model_path TEXT,
                    report_path TEXT)""")
                for name, created, score in (("newer", "2026-12-27T00:00:00Z", 0.91), ("older", "2026-12-26T00:00:00Z", 0.72)):
                    db.execute("""INSERT INTO regression_experiments VALUES
                        (?, ?, 'Demo', 'local.csv', 'Ridge', 20, 3, 'y',
                         0.4, 0.6, ?, 0.75, 0.02, ?, 'model.joblib', 'report.json')""",
                        (name, created, score, "c" * 64))
            runtime = AtlasRuntime(MetacognitiveLedger("Atlas"))
            reports = runtime.review_experiment_registry(str(path), limit=2)
            self.assertEqual(len(reports), 2)
            self.assertIn("newer", reports[0].reflection["topic"])
            self.assertIn("older", reports[1].reflection["topic"])
            self.assertEqual(reports[0].system_snapshot["evidence_count"], 4)
            self.assertEqual(reports[1].system_snapshot["evidence_count"], 8)
            self.assertTrue(all(not report.execution_performed for report in reports))
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM regression_experiments").fetchone()[0], 2)
    def test_current_atlas_registry_schema_flows_into_runtime(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "retention.sqlite3"
            with sqlite3.connect(path) as db:
                db.execute("""CREATE TABLE experiments (
                    dataset TEXT PRIMARY KEY, task TEXT NOT NULL, rows INTEGER NOT NULL,
                    features INTEGER NOT NULL, target TEXT NOT NULL, metrics_json TEXT NOT NULL,
                    model_path TEXT NOT NULL, dataset_sha256 TEXT NOT NULL)""")
                db.executemany("INSERT INTO experiments VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [
                    ("iris", "classification", 150, 4, "target",
                     json.dumps({"accuracy": 0.93, "f1_weighted": 0.93}),
                     "models/iris.joblib", "d" * 64),
                    ("diabetes", "regression", 442, 10, "target",
                     json.dumps({"mae": 44.5, "rmse": 54.6, "r2": 0.44}),
                     "models/diabetes.joblib", "e" * 64),
                ])
            runtime = AtlasRuntime(MetacognitiveLedger("Atlas"))
            reports = runtime.review_experiment_registry(str(path), limit=10)
            self.assertEqual(len(reports), 2)
            by_dataset = {report.reflection["topic"].split(": ", 1)[1]: report for report in reports}
            self.assertIn("iris", by_dataset)
            self.assertIn("RandomForestClassifier", by_dataset["iris"].reflection["initial_conclusion"])
            self.assertIn("diabetes", by_dataset)
            self.assertIn("RandomForestRegressor", by_dataset["diabetes"].reflection["initial_conclusion"])
            self.assertEqual(by_dataset["diabetes"].system_snapshot["evidence_count"], 4)
            self.assertEqual(by_dataset["iris"].system_snapshot["evidence_count"], 8)
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM experiments").fetchone()[0], 2)
    def test_generated_atlas_registry_end_to_end_when_available(self):
        database = Path(__file__).resolve().parents[1] / "atlas" / "retention.sqlite3"
        if not database.is_file():
            self.skipTest("The training workflow creates atlas/retention.sqlite3 before this test.")
        records = ExperimentEvidenceConnector.from_sqlite(database, limit=100)
        self.assertGreater(len(records), 0)
        datasets = {record.dataset for record in records}
        self.assertIn("iris", datasets)
        self.assertIn("diabetes", datasets)
        runtime = AtlasRuntime(MetacognitiveLedger("Atlas"))
        reports = runtime.review_experiment_registry(str(database), limit=100)
        self.assertEqual(len(reports), len(records))
        self.assertEqual(reports[-1].system_snapshot["evidence_count"], 4 * len(records))
        self.assertTrue(all(report.disposition == "reviewed_no_action_proposed" for report in reports))
    def test_sqlite_missing_table_fails_clearly(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "empty.sqlite"
            sqlite3.connect(path).close()
            with self.assertRaisesRegex(ValueError, "Missing table"):
                ExperimentEvidenceConnector.from_sqlite(path)


if __name__ == "__main__":
    unittest.main()
