# LLM Data Lab v3 — regression extension

This add-on introduces mixed-type regression baselines:
- Random Forest Regressor
- Extra Trees Regressor
- Ridge Regression
- Histogram Gradient Boosting Regressor

It evaluates MAE, RMSE, R² and shuffled K-fold CV R², fingerprints the input dataset, serializes the fitted pipeline, writes JSON reports, and stores results in a separate `regression_experiments` SQLite table.

## Run
```bash
python -m pip install -r v3_regression_addon/requirements.txt
cd v3_regression_addon
python -m llm_data_lab.regression --input data.csv --target numeric_target
```

This add-on is designed to be merged into the prior v2 project root. Copy `llm_data_lab/regression.py` and `llm_data_lab/__init__.py` into the existing `llm_data_lab/` package. The runner uses its package root for `retention.sqlite`, `models/`, and `reports/`.

No API keys or private credentials are required. Do not commit credentials, private datasets, or personally identifying records.