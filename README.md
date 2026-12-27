# LLM LAB — recovered project snapshot

Partial recovery only. This commit contains the recovered Mushroom training script and UCI Wine training report. The original retention module, SQLite registry, Iris/Breast Cancer/Diabetes artifacts, and complete datasets were not available in the prior-chat File Library during this recovery. Nothing missing has been fabricated.

## Mushroom experiment

Install dependencies with `pip install -r requirements.txt`, then run `python training/mushroom/train_mushroom_model.py`. The script fetches UCI dataset 73, trains a Random Forest pipeline, prints evaluation metrics, and saves `mushroom_random_forest.joblib` locally. Educational use only; never use it to determine whether a real mushroom is safe to eat.

See [RECOVERY_STATUS.md](RECOVERY_STATUS.md) for provenance and outstanding files.

## v3 regression extension

A separate, tested regression add-on is available in [`v3_regression_addon/`](v3_regression_addon/). It adds Random Forest, Extra Trees, Ridge, and Histogram Gradient Boosting regression workflows with MAE/RMSE/R², cross-validation, dataset fingerprints, model serialization, JSON reports, and a SQLite experiment table. See its README for installation and integration notes.

## Integrated Atlas runtime

The integrated runtime in [`atlas/runtime.py`](atlas/runtime.py) composes the metacognitive ledger, structured reflection engine, and conscience-style action screening into one auditable review report. It supports opt-in JSONL journaling and never executes proposed actions. See [`docs/ATLAS_RUNTIME.md`](docs/ATLAS_RUNTIME.md) for the API, disposition meanings, privacy notes, and scientific limitations.

The runtime's functional self-modeling and dialogue are not evidence of consciousness, sentience, or subjective experience. Integration tests are in `tests/test_runtime.py`.

## Experiment registry integration

Atlas can import v3 regression JSON reports and read both the current `experiments` SQLite table (classification and regression baselines) and the earlier `regression_experiments` table in read-only mode. Use `AtlasRuntime.review_experiment(report_path)` for one JSON report or `AtlasRuntime.review_experiment_registry(database_path)` to review all records from a SQLite registry. See [`docs/EXPERIMENT_INTEGRATION.md`](docs/EXPERIMENT_INTEGRATION.md).

## Defensive security posture auditor

Atlas now includes a dependency-free, authorization-gated HTTP/TCP posture auditor in [`atlas/security_audit.py`](atlas/security_audit.py). It defaults to loopback, uses low-impact GET and TCP connect checks, redacts cookie values and URL query strings from reports, and writes JSON/Markdown output. It is not an exploit framework or a substitute for an authorized professional penetration test. See [`docs/SECURITY_AUDIT.md`](docs/SECURITY_AUDIT.md).

## OpenMinion brain integration

Atlas can delegate language-model inference and session continuity to OpenMinion while retaining its own evidence ledger, reflection, and action screening. Install the optional dependency with `pip install -r requirements-openminion.txt`. See [docs/OPENMINION_BRAIN.md](docs/OPENMINION_BRAIN.md) and [examples/openminion_brain.py](examples/openminion_brain.py). The adapter explicitly exposes no model-callable tools; generated answers are not treated as evidence and Atlas never executes proposed actions.
