# Training datasets

Run `python training/export_datasets.py` from the repository root to create
CSV copies of Iris, Breast Cancer Wisconsin Diagnostic, Diabetes, Wine
cultivar, and UCI Mushroom in `data/raw/`.

The first four use scikit-learn's bundled dataset loaders. Mushroom is fetched
from UCI ML Repository dataset ID 73 using `ucimlrepo`. The exporter writes a
manifest with row counts, sources, and SHA-256 hashes for the exact CSV bytes.

The generated CSV files are materialized when the script runs; this commit
contains the reproducible exporter, not the downloaded CSV payloads. The
historical retention database and unrecovered experiment artifacts are still
not present and have not been fabricated.
