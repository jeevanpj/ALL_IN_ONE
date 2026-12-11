# ALL IN ONE roadmap

## Release 0.1 — Public-data intelligence MVP
- [x] Unified Streamlit application shell
- [x] Command Center and sidebar navigation
- [x] Global earthquake map and configured city map
- [x] Open-Meteo weather and air-quality views
- [x] USGS recent earthquake catalogue
- [x] GDACS global multi-hazard alert workspace (earthquakes, cyclones, floods, volcanoes, droughts and wildfires)
- [x] Google News RSS headline search with publisher links and available images
- [x] Sports scores and fixtures for cricket, football, basketball and tennis
- [x] India-focused dashboard for city conditions, headlines, earthquakes, economy and airport reference data
- [x] World Bank annual indicators
- [x] Source registry, freshness notes and CSV downloads

## Release 0.2 — Data platform
- [x] Sports status and competition filters; provider-hosted match detail links
- [ ] Competition standings and richer in-app match detail views
- [ ] PostgreSQL persistence and migrations
- [x] Append-only local SQLite ingestion runs and saved dataset snapshots
- [ ] External PostgreSQL persistence, migrations and hosted dataset manifests
- [x] Local Windows scheduled collector with bounded retries and run logging (provider-specific rate-limit backoff remains planned)
- [x] Generic data-quality and snapshot-freshness checks (schema-specific validation remains planned)
- [x] Search across locally saved AIO dataset snapshots (not live provider-wide search)

## Release 0.3 — Global geospatial and transport
- [ ] MapLibre vector map with viewport-aware loading
- [x] Global major/medium airport reference layer from OurAirports (not live operational status)
- [x] Road route planner with distance and base-duration estimates (no live traffic)\n- [x] Nearby mapped railway station explorer (reference data only)\n- [ ] Integrated cross-layer map for roads, rail, weather and disaster data
- [x] Regional live aircraft map with plane symbols and short session trails through OpenSky (coverage/quotas apply)
- [x] Selected-aircraft trajectory view using OpenSky experimental tracks (when available)
- [x] Previous-day airport arrivals/departures history and route lookup through OpenSky (nightly batch; not live operational status)
- [x] Airport-to-airport scheduled flight search integration (OAG free API key required; provider quota/coverage apply)
- [ ] Live commercial flight schedules, airport arrivals/departures and delay status through a suitable provider
- [ ] Maritime vessel-position and port-event connectors after provider terms/access review
- [ ] Road traffic and rail status/connectors after provider terms/access review
- [ ] Authorized public webcam embeds only

## Release 0.4 — Intelligence
- [ ] Search and document retrieval with citations
- [ ] Local-first LLM and RAG
- [ ] Knowledge graph
- [ ] Forecasting, anomaly detection and scenario analysis

Principles: no fabricated live status; distinguish forecasts, model output, historical statistics and observations; follow provider terms, licences, quotas and attribution rules.
