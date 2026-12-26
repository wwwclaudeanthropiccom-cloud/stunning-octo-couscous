# LLM LAB / Atlas — cross-chat recovery inventory

Updated: 2026-12-26

This file records what was located in prior ChatGPT conversations and the
File Library during the recovery pass. It deliberately distinguishes
verified files from historical descriptions so that missing artifacts are
not represented as recovered.

## Verified prior-chat files

- `train_mushroom_model.py`: UCI Mushroom dataset (UCI ID 73) training
  script; fetches the dataset at runtime, preprocesses categorical features,
  trains a Random Forest pipeline, reports classification metrics, and saves
  a joblib model. This source is already represented in
  `training/mushroom/train_mushroom_model.py` in this repository.
- `uci_wine_training_report.json`: UCI Wine cultivar-classification report
  (178 rows, 13 features; holdout accuracy 1.0; five-fold CV mean 0.9830).
  This report is already represented in `reports/uci_wine_training_report.json`.

## Historical archive references found in earlier conversations

Earlier conversation records mention these archive names and describe their
contents, but the actual ZIP binaries were not available in the searchable
File Library in this recovery pass:

- `llm_data_lab_retention_bundle.zip`
- `llm_data_lab_retention_updated.zip`
- `llm_data_lab_research_platform_v2.zip` — previously described as
  containing a SQLite experiment registry, retention module, 11 experiments,
  10 model artifacts, reports, an automated runner, UCI discovery, and tests.
- `llm_data_lab_mushroom_addendum.zip`

These descriptions are provenance notes only. The archive contents have not
been independently inspected or restored here. In particular, the historical
SQLite database, original retention source, original 11 experiment records,
and 10 model artifacts are not confirmed present in this repository.

## Current repository recovery boundary

The repository includes the reproducible dataset exporter, baseline training
runner, lightweight SQLite retention interface, Mushroom trainer, Wine report,
and CI workflow. The generated CSV datasets, trained model binaries, training
report, and SQLite database are produced by the workflow; they are not
confirmed present until a successful workflow run and resulting commit are
verified.

## Next recovery inputs

To restore the historical archive contents, the actual ZIP files (or their
individual extracted files) must be made available in the File Library or
uploaded into a conversation. Do not reconstruct historical model binaries,
database rows, or experiment results from descriptions alone.
