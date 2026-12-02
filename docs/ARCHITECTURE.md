# AIO architecture and release boundary

## Product shape
AIO is one application with a shared navigation shell, source registry and provenance rules. Modules are views over shared public-data adapters.

## Release 0.1 runtime
- `app.py`: Streamlit presentation layer and navigation.
- `src/aio_services.py`: API requests, parsing, normalization and cache policies.
- `src/aio_live_data_collector.py`: local on-demand JSON/CSV archive for weather and earthquake data.
- `config/source_registry.csv`: provider and integration metadata.
- `sql/aio_database_schema.sql`: PostgreSQL starter schema; dashboard currently runs without PostgreSQL.

## Connected public sources
- Open-Meteo Forecast and Air Quality APIs: model products, not ground-station observations.
- USGS ComCat GeoJSON: recent event catalogue; source event time differs from AIO retrieval time.
- Google News RSS: headline search results and publisher URLs; no full-article republication.\n- SportScore: match scores/listings for cricket, football, basketball and tennis; provider attribution is displayed in the Sports page.
- World Bank Indicators API: annual historical indicators, subject to reporting delay.
- CARTO GL style: configured basemap; review usage terms before scaling.

## Execution model
Dashboard requests are on-demand with Streamlit cache TTLs. The local collector runs only when manually started or scheduled by the user. Release 0.1 does not include a persistent scheduler or continuously running warehouse.

## Provenance
Keep provider event time, publication/index-seen time, AIO retrieval time, source URL and data-type semantics distinct. Cache TTL is not a guarantee of upstream freshness.

## Future adapter acceptance checklist
Record official docs, licence and attribution, geography, authentication, quotas, update cadence, response schema, quality checks, cache policy, outage behaviour and automated tests before adding a connector.
