"""Mixed-type regression baselines for the LLM Data Lab.

Input CSV must contain one numeric target column and feature columns.
No automatic model deployment or external data transfer is performed.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor, ExtraTreesRegressor, HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "retention.sqlite"
MODEL_DIR = ROOT / "models"
REPORT_DIR = ROOT / "reports"

def dataset_fingerprint(frame: pd.DataFrame) -> str:
    return hashlib.sha256(frame.to_csv(index=False, lineterminator="\\n").encode()).hexdigest()

def make_pipeline(X: pd.DataFrame, model_name: str):
    categorical = list(X.select_dtypes(include=["object", "category", "bool"]).columns)
    numeric = [c for c in X.columns if c not in categorical]
    transformers = []
    if categorical:
        transformers.append(("categorical", Pipeline([
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore"))
        ]), categorical))
    if numeric:
        steps = [("imputer", SimpleImputer(strategy="median"))]
        if model_name == "Ridge":
            steps.append(("scale", StandardScaler()))
        transformers.append(("numeric", Pipeline(steps), numeric))
    pre = ColumnTransformer(transformers, sparse_threshold=0.0)
    estimators = {
        "Random Forest": RandomForestRegressor(n_estimators=300, random_state=42, n_jobs=-1),
        "Extra Trees": ExtraTreesRegressor(n_estimators=300, random_state=42, n_jobs=-1),
        "Ridge": Ridge(alpha=1.0),
        "Hist Gradient Boosting": HistGradientBoostingRegressor(random_state=42)
    }
    return Pipeline([("preprocess", pre), ("regressor", estimators[model_name])])

def ensure_registry(con):
    con.execute("""CREATE TABLE IF NOT EXISTS regression_experiments (
      experiment_id TEXT PRIMARY KEY, created_utc TEXT NOT NULL, dataset_name TEXT NOT NULL,
      dataset_source TEXT NOT NULL, model_name TEXT NOT NULL, n_rows INTEGER NOT NULL,
      n_features INTEGER NOT NULL, target_name TEXT NOT NULL, test_mae REAL NOT NULL,
      test_rmse REAL NOT NULL, test_r2 REAL NOT NULL, cv_r2_mean REAL NOT NULL,
      cv_r2_std REAL NOT NULL, dataset_sha256 TEXT NOT NULL, model_path TEXT NOT NULL,
      report_path TEXT NOT NULL)""")

def run_regression(csv_path: str, target: str, name: str | None = None,
                   models=None, test_size=.25, cv=5):
    frame = pd.read_csv(csv_path, na_values=["?", "NA", ""])
    if target not in frame.columns:
        raise ValueError(f"Target {target!r} not in columns {list(frame.columns)}")
    frame = frame.dropna(subset=[target]).copy()
    y = pd.to_numeric(frame.pop(target), errors="raise")
    if not np.isfinite(y).all():
        raise ValueError("Target contains non-finite values.")
    X = frame
    if len(X) < 10:
        raise ValueError("At least 10 usable rows are required.")
    fingerprint_frame = X.copy()
    fingerprint_frame[target] = y
    digest = dataset_fingerprint(fingerprint_frame)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=42
    )
    folds = min(cv, len(X_train))
    if folds < 2:
        raise ValueError("At least two training rows are required for CV.")
    MODEL_DIR.mkdir(exist_ok=True)
    REPORT_DIR.mkdir(exist_ok=True)
    models = models or ["Random Forest", "Extra Trees", "Ridge"]
    outputs = []
    dataset_name = name or Path(csv_path).stem.replace("_", " ").title()
    source = str(Path(csv_path).resolve())
    for model_name in models:
        pipe = make_pipeline(X, model_name)
        scores = cross_validate(pipe, X_train, y_train, cv=KFold(n_splits=folds, shuffle=True, random_state=42),
                                scoring="r2", n_jobs=1)
        pipe.fit(X_train, y_train)
        pred = pipe.predict(X_test)
        mae = float(mean_absolute_error(y_test, pred))
        rmse = float(np.sqrt(mean_squared_error(y_test, pred)))
        r2 = float(r2_score(y_test, pred))
        slug = model_name.lower().replace(" ", "_")
        exp_id = f"{Path(csv_path).stem.lower()}_{slug}"
        model_path = MODEL_DIR / f"{exp_id}.joblib"
        report_path = REPORT_DIR / f"{exp_id}.json"
        joblib.dump(pipe, model_path)
        report = {
            "experiment_id": exp_id, "dataset": dataset_name, "source": source,
            "task": "regression", "model": model_name, "rows": len(X),
            "features": X.shape[1], "target": target, "dataset_sha256": digest,
            "split": {"test_size": test_size, "random_state": 42, "cv_folds": folds},
            "metrics": {"test_mae": mae, "test_rmse": rmse, "test_r2": r2,
                        "cv_r2_mean": float(scores["test_score"].mean()),
                        "cv_r2_std": float(scores["test_score"].std())},
            "artifacts": {"model": str(model_path.relative_to(ROOT)),
                          "report": str(report_path.relative_to(ROOT))},
            "limitations": "Educational baseline; not a production reliability guarantee."
        }
        report_path.write_text(json.dumps(report, indent=2))
        with sqlite3.connect(DB) as con:
            ensure_registry(con)
            con.execute("INSERT OR REPLACE INTO regression_experiments VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (exp_id, datetime.now(timezone.utc).isoformat(), dataset_name, source,
                 model_name, len(X), X.shape[1], target, mae, rmse, r2,
                 report["metrics"]["cv_r2_mean"], report["metrics"]["cv_r2_std"],
                 digest, str(model_path.relative_to(ROOT)), str(report_path.relative_to(ROOT))))
        outputs.append(report)
    return outputs

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="CSV path")
    parser.add_argument("--target", required=True, help="Numeric target column")
    parser.add_argument("--name")
    parser.add_argument("--models", nargs="+",
        choices=["Random Forest", "Extra Trees", "Ridge", "Hist Gradient Boosting"],
        default=["Random Forest", "Extra Trees", "Ridge"])
    args = parser.parse_args()
    for report in run_regression(args.input, args.target, args.name, args.models):
        print(json.dumps({"experiment_id": report["experiment_id"], **report["metrics"]}, indent=2))

if __name__ == "__main__":
    main()
