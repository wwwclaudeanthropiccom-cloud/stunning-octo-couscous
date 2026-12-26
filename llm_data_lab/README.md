# LLM Data Lab — integrated package

This source tree contains reproducible classification, regression, neural-network and UCI catalogue workflows, plus a local SQLite experiment-retention API.

## Install
`pip install -r llm_data_lab/requirements.txt`

## Run
- Classification: `python -m llm_data_lab.classification --input data.csv --target target`
- Regression: `python -m llm_data_lab.regression --input data.csv --target numeric_target`
- Neural network: `python -m llm_data_lab.neural --input data.csv --target target --task classification`
- UCI discovery: `python -m llm_data_lab.uci_discovery --output uci_catalog.json`

Historical retention artifacts and the 13-record registry are included in the companion integrated archive in the ChatGPT Library. The repository source is public; do not add credentials or private datasets.

Mushroom (UCI 73; DOI 10.24432/C5959T) remains an educational-only pending experiment. No model or metrics are claimed. Never use it to assess real mushroom safety. This project does not update ChatGPT model weights.