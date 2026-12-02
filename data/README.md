# Data directories

- sample/: reference/sample data only; never present these as live global measurements.
- raw/: original JSON responses written by the optional local collector.
- processed/: normalized CSV snapshots written by the collector.
- manifests/: dataset collection manifests (reserved for the next ingestion iteration).

The Streamlit dashboard reads public providers on demand and caches results. It does not need pre-populated local CSV files. Do not commit secrets or private data.
