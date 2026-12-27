# Atlas ↔ LLM Data Lab experiment integration

## What is connected

`atlas.experiments.ExperimentEvidenceConnector` imports experiment metadata and evaluation metrics into Atlas from:

1. JSON reports written by the v3 regression runner.
2. The current Atlas `experiments` SQLite table, including classification and regression baseline metrics.
3. The earlier v3 `regression_experiments` SQLite table, opened strictly in read-only mode.

It does not load raw training rows, deserialize model artifacts, modify the database, or rerun training.

## JSON report flow

```python
from atlas.experiments import ExperimentEvidenceConnector
from atlas.metacognition import MetacognitiveLedger
from atlas.runtime import AtlasRuntime

ledger = MetacognitiveLedger("Atlas")
record = ExperimentEvidenceConnector.from_json_report("reports/demo_rf.json")
ExperimentEvidenceConnector.attach_to_ledger(record, ledger)

runtime = AtlasRuntime(ledger)
report = runtime.review(record.to_reflection_input())
print(report.to_dict())
```

## SQLite registry flow

```python
from atlas.metacognition import MetacognitiveLedger
from atlas.runtime import AtlasRuntime

records = ExperimentEvidenceConnector.from_sqlite(
    "v3_regression_addon/retention.sqlite",
    limit=50,
)
runtime = AtlasRuntime(MetacognitiveLedger("Atlas"))
reports = runtime.review_experiment_registry(
    "v3_regression_addon/retention.sqlite", limit=50
)
for report in reports:
    print(report.to_dict())
```

The database reader opens SQLite with `mode=ro` and selects only from the fixed `experiments` or `regression_experiments` table. For the current Atlas schema it parses `metrics_json` and maps dataset, task, dimensions, target, model family, and SHA-256 fingerprint. The earlier v3 regression schema remains supported. The JSON reader validates required fields, dataset fingerprint format, and finite numeric metrics.

`AtlasRuntime.review_experiment_registry(path, limit=...)` is the integrated path: it reads the registry, attaches each row's evidence, and returns one reflection report per experiment. The source database is opened read-only; an empty registry returns an empty list. Each report snapshot shows the cumulative evidence imported up to that row.

## Evidence handling

Each imported experiment adds four provenance-tagged evidence statements to the metacognitive ledger: experiment identity, dataset dimensions/target, metrics, and SHA-256 fingerprint. Evidence confidence is deliberately initialized at 0.5; it is not inferred from a model score. The runtime's reflection describes reported metrics without claiming that the experiment has been reproduced.

## Current boundaries

- The JSON report adapter currently supports the v3 regression report schema. The SQLite adapter supports both the current Atlas classification/regression registry and the earlier v3 regression registry.
- It imports metadata and metrics only, not training data or serialized models.
- A report is a record of a run, not independent verification that the run occurred as described.
- Metrics are context-dependent; no threshold here declares a model good, fair, safe, or deployment-ready.
- The runtime produces analysis only and never executes proposed actions.
- Persistence of reflection output remains opt-in through the runtime journal.
- Do not store secrets, credentials, private data, or raw personal records in reports or journals.

## Tests

```bash
python -m unittest discover -s tests -v
```
