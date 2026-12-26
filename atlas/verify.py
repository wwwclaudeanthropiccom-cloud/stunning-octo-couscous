"""Integrity checks for Atlas datasets, models, report, and SQLite registry."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import joblib
import pandas as pd

from .retention import list_experiments

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "atlas_training_report.json"
RAW = ROOT / "data" / "raw"
MODELS = ROOT / "models"


def verify_artifacts() -> dict:
    if not REPORT.exists():
        raise FileNotFoundError(f"Missing training report: {REPORT}")
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    experiments = report.get("experiments")
    if not isinstance(experiments, list) or not experiments:
        raise ValueError("Training report contains no experiments")

    registry = {row["dataset"]: row for row in list_experiments()}
    verified = []
    for item in experiments:
        name = item["dataset"]
        dataset_path = RAW / f"{name}.csv"
        model_path = ROOT / item["model_path"]
        if not dataset_path.is_file() or not model_path.is_file():
            raise FileNotFoundError(f"{name}: dataset or model artifact is missing")

        digest = hashlib.sha256(dataset_path.read_bytes()).hexdigest()
        if digest != item["dataset_sha256"]:
            raise ValueError(f"{name}: dataset SHA-256 does not match report")

        frame = pd.read_csv(dataset_path)
        target = item["target"]
        if target not in frame.columns:
            raise ValueError(f"{name}: target column {target!r} is missing")
        features = frame.drop(columns=[target])
        if len(features.columns) != item["features"] or len(frame) != item["rows"]:
            raise ValueError(f"{name}: dataset dimensions differ from report")

        model = joblib.load(model_path)
        predictions = model.predict(features.head(min(8, len(features))))
        if len(predictions) != min(8, len(features)):
            raise ValueError(f"{name}: model returned an unexpected prediction count")

        registered = registry.get(name)
        if registered is None:
            raise ValueError(f"{name}: missing from SQLite experiment registry")
        for key in ("task", "rows", "features", "target", "model_path", "dataset_sha256"):
            if registered[key] != item[key]:
                raise ValueError(f"{name}: registry field {key!r} differs from report")
        if registered["metrics"] != item["metrics"]:
            raise ValueError(f"{name}: registry metrics differ from report")
        if not all(math.isfinite(float(value)) for value in item["metrics"].values()):
            raise ValueError(f"{name}: non-finite metric value")

        verified.append({
            "dataset": name,
            "rows": int(len(frame)),
            "features": int(len(features.columns)),
            "model_load": "ok",
            "prediction_smoke_test": "ok",
            "dataset_hash": "ok",
            "registry": "ok",
        })

    if set(registry) != {item["dataset"] for item in experiments}:
        raise ValueError("SQLite registry and training report contain different experiment sets")
    return {"status": "ok", "verified_experiments": len(verified), "checks": verified}


def main() -> None:
    result = verify_artifacts()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
