"""Rebuild LLM LAB training CSVs from canonical dataset loaders.

Run from the repository root:
    python -m pip install -r requirements.txt
    python training/export_datasets.py

Writes CSVs under data/raw/. Mushroom is educational only; never use it to
decide whether a real mushroom is safe to eat.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import pandas as pd
from sklearn.datasets import load_breast_cancer, load_diabetes, load_iris, load_wine

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw"

def save_dataset(name, loader):
    bunch = loader(as_frame=True)
    frame = bunch.data.copy()
    frame["target"] = bunch.target
    path = OUT / f"{name}.csv"
    frame.to_csv(path, index=False)
    return {
        "name": name, "path": str(path.relative_to(ROOT)),
        "rows": int(len(frame)), "features": int(frame.shape[1] - 1),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "source": "scikit-learn built-in dataset loader",
    }

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    records = [
        save_dataset("iris", load_iris),
        save_dataset("breast_cancer_wisconsin_diagnostic", load_breast_cancer),
        save_dataset("diabetes", load_diabetes),
        save_dataset("wine_cultivar", load_wine),
    ]
    try:
        from ucimlrepo import fetch_ucirepo
        dataset = fetch_ucirepo(id=73)
        frame = dataset.data.features.copy()
        targets = dataset.data.targets
        for col in targets.columns:
            frame[col] = targets[col].values
        frame = frame.replace("?", pd.NA)
        path = OUT / "mushroom.csv"
        frame.to_csv(path, index=False)
        records.append({
            "name": "mushroom", "path": str(path.relative_to(ROOT)),
            "rows": int(len(frame)), "features": int(dataset.data.features.shape[1]),
            "target": list(targets.columns),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "source": "UCI Machine Learning Repository dataset ID 73",
            "safety": "Educational only; never use to determine whether a real mushroom is safe to eat.",
        })
    except Exception as exc:
        print(f"WARNING: Mushroom export failed: {exc}")
    manifest = {"generated_by": "training/export_datasets.py", "datasets": records}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    for item in records:
        print(f"{item['name']}: {item['rows']} rows -> {item['path']}")

if __name__ == "__main__":
    main()
