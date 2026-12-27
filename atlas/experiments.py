"""Read-only bridge from LLM Data Lab experiment artifacts into Atlas.

Supported inputs:
- JSON reports emitted by the v3 regression runner.
- The v3 SQLite regression_experiments table (opened read-only).

The bridge imports experiment metadata and metrics, never raw feature rows or
serialized models. It does not infer causal claims or treat scores as proof of
deployment readiness. Sources and dataset fingerprints are retained for audit.
"""
from __future__ import annotations

import json
import math
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from atlas.metacognition import Evidence, MetacognitiveLedger
from atlas.reflection import ReflectionInput


@dataclass(frozen=True)
class ExperimentRecord:
    experiment_id: str
    dataset: str
    task: str
    model: str
    rows: int
    features: int
    target: str
    metrics: dict[str, float]
    dataset_sha256: str
    source: str
    limitations: tuple[str, ...] = ()

    def evidence_statements(self) -> tuple[str, ...]:
        metrics = ", ".join(f"{key}={value:.6g}" for key, value in sorted(self.metrics.items()))
        return (
            f"Experiment {self.experiment_id}: dataset={self.dataset}; task={self.task}; model={self.model}.",
            f"Dataset shape: {self.rows} rows, {self.features} features; target={self.target}.",
            f"Evaluation metrics: {metrics}.",
            f"Dataset SHA-256: {self.dataset_sha256}.",
        )

    def to_reflection_input(self) -> ReflectionInput:
        metric_summary = ", ".join(
            f"{key}={value:.6g}" for key, value in sorted(self.metrics.items())
        )
        conclusion = (
            f"The recorded {self.model} {self.task} experiment on {self.dataset} "
            f"reported {metric_summary}. These are recorded results, not a claim "
            "that the model generalizes or is suitable for deployment."
        )
        assumptions = (
            "The report accurately describes the run that produced it.",
            "The evaluation split and metrics are appropriate for the intended use.",
            "The dataset and target are representative of the intended deployment setting.",
        )
        limitations = self.limitations + (
            "A stored report is not an independent reproduction of the experiment.",
            "Metrics alone do not establish causality, fairness, safety, or deployment readiness.",
        )
        return ReflectionInput(
            topic=f"Experiment review: {self.experiment_id}",
            conclusion=conclusion,
            supporting_evidence=self.evidence_statements(),
            assumptions=assumptions,
            confidence=0.5,
            known_limitations=limitations,
        )


class ExperimentEvidenceConnector:
    """Validate experiment artifacts and attach their metadata to Atlas."""

    REQUIRED_REPORT_FIELDS = {
        "experiment_id", "dataset", "task", "model", "rows", "features",
        "target", "dataset_sha256", "metrics",
    }
    ATLAS_TABLE = "experiments"
    REGRESSION_TABLE = "regression_experiments"

    @staticmethod
    def _finite_metrics(value: Any) -> dict[str, float]:
        if not isinstance(value, dict) or not value:
            raise ValueError("metrics must be a non-empty object")
        result: dict[str, float] = {}
        for key, raw in value.items():
            if isinstance(raw, bool) or not isinstance(raw, (int, float)):
                raise ValueError(f"metric {key!r} must be numeric")
            number = float(raw)
            if not math.isfinite(number):
                raise ValueError(f"metric {key!r} must be finite")
            result[str(key)] = number
        return result

    @classmethod
    def from_json_report(cls, path: str | Path) -> ExperimentRecord:
        report_path = Path(path).expanduser().resolve()
        payload = json.loads(report_path.read_text(encoding="utf-8"))
        missing = cls.REQUIRED_REPORT_FIELDS - payload.keys()
        if missing:
            raise ValueError(f"Experiment report missing fields: {sorted(missing)}")
        rows, features = payload["rows"], payload["features"]
        if isinstance(rows, bool) or not isinstance(rows, int) or rows < 1:
            raise ValueError("rows must be a positive integer")
        if isinstance(features, bool) or not isinstance(features, int) or features < 1:
            raise ValueError("features must be a positive integer")
        fingerprint = payload["dataset_sha256"]
        if not isinstance(fingerprint, str) or len(fingerprint) != 64:
            raise ValueError("dataset_sha256 must be a 64-character hex digest")
        try:
            int(fingerprint, 16)
        except ValueError as exc:
            raise ValueError("dataset_sha256 must be hexadecimal") from exc
        for key in ("experiment_id", "dataset", "task", "model", "target"):
            if not isinstance(payload[key], str) or not payload[key].strip():
                raise ValueError(f"{key} must be a non-empty string")
        artifact_limits = payload.get("limitations", ())
        if isinstance(artifact_limits, str):
            artifact_limits = (artifact_limits,)
        if not isinstance(artifact_limits, (list, tuple)):
            raise ValueError("limitations must be a string or list of strings")
        return ExperimentRecord(
            experiment_id=payload["experiment_id"],
            dataset=payload["dataset"],
            task=payload["task"],
            model=payload["model"],
            rows=rows,
            features=features,
            target=payload["target"],
            metrics=cls._finite_metrics(payload["metrics"]),
            dataset_sha256=fingerprint.lower(),
            source=str(report_path),
            limitations=tuple(str(item) for item in artifact_limits),
        )

    @classmethod
    def from_sqlite(
        cls, database: str | Path, *, limit: int = 100
    ) -> list[ExperimentRecord]:
        """Read either supported registry schema using SQLite read-only mode.

        Current Atlas runs use the `experiments` table. The earlier v3
        regression add-on uses `regression_experiments`; both are supported.
        """
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be an integer from 1 to 1000")
        db_path = Path(database).expanduser().resolve()
        if not db_path.is_file():
            raise FileNotFoundError(db_path)
        uri = db_path.as_uri() + "?mode=ro"
        with sqlite3.connect(uri, uri=True) as connection:
            connection.row_factory = sqlite3.Row
            tables = {
                row[0] for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            if cls.ATLAS_TABLE in tables:
                schema = "atlas"
                rows = connection.execute(
                    "SELECT dataset, task, rows, features, target, metrics_json, "
                    "model_path, dataset_sha256 FROM experiments ORDER BY dataset LIMIT ?",
                    (limit,),
                ).fetchall()
            elif cls.REGRESSION_TABLE in tables:
                schema = "v3_regression"
                rows = connection.execute(
                    "SELECT experiment_id, dataset_name, model_name, n_rows, "
                    "n_features, target_name, test_mae, test_rmse, test_r2, "
                    "cv_r2_mean, cv_r2_std, dataset_sha256, report_path "
                    f"FROM {cls.REGRESSION_TABLE} ORDER BY created_utc DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            else:
                raise ValueError("Missing table: experiments or regression_experiments")

        records: list[ExperimentRecord] = []
        for row in rows:
            fingerprint = row["dataset_sha256"]
            if not isinstance(fingerprint, str) or len(fingerprint) != 64:
                raise ValueError("Registry dataset_sha256 must be a 64-character hex digest")
            try:
                int(fingerprint, 16)
            except ValueError as exc:
                raise ValueError("Registry dataset_sha256 must be hexadecimal") from exc

            if schema == "atlas":
                for field_name in ("dataset", "task", "target", "model_path"):
                    if not isinstance(row[field_name], str) or not row[field_name].strip():
                        raise ValueError(f"Registry {field_name} must be a non-empty string")
                for field_name in ("rows", "features"):
                    value = row[field_name]
                    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                        raise ValueError(f"Registry {field_name} must be a positive integer")
                try:
                    raw_metrics = json.loads(row["metrics_json"])
                except (TypeError, json.JSONDecodeError) as exc:
                    raise ValueError("Registry metrics_json must contain valid JSON") from exc
                model = "RandomForestClassifier" if row["task"] == "classification" else "RandomForestRegressor" if row["task"] == "regression" else Path(row["model_path"]).stem
                records.append(ExperimentRecord(
                    experiment_id=row["dataset"],
                    dataset=row["dataset"],
                    task=row["task"],
                    model=model,
                    rows=row["rows"],
                    features=row["features"],
                    target=row["target"],
                    metrics=cls._finite_metrics(raw_metrics),
                    dataset_sha256=fingerprint.lower(),
                    source=f"sqlite:{db_path}#experiments:{row['dataset']}",
                    limitations=(
                        "Loaded from the Atlas registry; stored metrics were not independently re-run.",
                        "The registry identifies a Random Forest baseline, not a deployment guarantee.",
                    ),
                ))
            else:
                metrics = {
                    "test_mae": row["test_mae"],
                    "test_rmse": row["test_rmse"],
                    "test_r2": row["test_r2"],
                    "cv_r2_mean": row["cv_r2_mean"],
                    "cv_r2_std": row["cv_r2_std"],
                }
                records.append(ExperimentRecord(
                    experiment_id=row["experiment_id"],
                    dataset=row["dataset_name"],
                    task="regression",
                    model=row["model_name"],
                    rows=int(row["n_rows"]),
                    features=int(row["n_features"]),
                    target=row["target_name"],
                    metrics=cls._finite_metrics(metrics),
                    dataset_sha256=fingerprint.lower(),
                    source=f"sqlite:{db_path}#{row['report_path']}",
                    limitations=(
                        "Loaded from the experiment registry; report file was not independently re-run.",
                    ),
                ))
        return records
    @staticmethod
    def attach_to_ledger(record: ExperimentRecord, ledger: MetacognitiveLedger) -> None:
        for statement in record.evidence_statements():
            ledger.add_evidence(Evidence(
                statement=statement,
                source=record.source,
                confidence=0.5,
            ))
        ledger.add_open_question(
            f"Reproduce experiment {record.experiment_id} from its original data and code."
        )
