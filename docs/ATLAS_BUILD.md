# Atlas build and recovery notes

## Current pipeline

1. `training/export_datasets.py` recreates the Iris, Breast Cancer Wisconsin Diagnostic, Diabetes, and Wine datasets from scikit-learn loaders and attempts to fetch UCI Mushroom (dataset 73).
2. `training/train_all.py` trains reproducible Random Forest baselines using an 80/20 holdout split and seed 42. Diabetes is treated as regression; the other datasets are classification.
3. Model artifacts are written to `models/`; metrics are written to `reports/atlas_training_report.json`.
4. Experiment metadata is retained in `atlas/retention.sqlite3`.
5. `python -m atlas.cli` lists registered experiments; add `--json` for JSON output.
6. GitHub Actions workflow `.github/workflows/build-atlas.yml` performs export, training, and commits generated artifacts to the default branch.

## Run locally

```bash
python -m pip install -r requirements.txt
python training/export_datasets.py
python training/train_all.py
python -m atlas.cli
```

## Important interpretation notes

- These are baseline educational experiments, not production or clinical decision systems.
- Holdout metrics are a first evaluation only; they are not a substitute for cross-validation, leakage review, calibration, fairness analysis, or external validation.
- Mushroom classification is educational only. Never use this model or dataset to decide whether a real mushroom is safe to eat.
- Generated datasets, models, and SQLite registry are outputs of the workflow. They should only be described as present after a successful run and verified commit.

## Recovery boundary

This Atlas scaffold is a reproducible reconstruction. It does not establish that the original historical retention module, original SQLite database, previous 11 experiments, or old model artifacts have been recovered. Those still require their original source files or archives.
