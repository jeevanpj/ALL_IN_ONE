# AIO architecture

The Streamlit interface is in `app.py`. Public API adapters, response parsing, cache policy and source metadata live in `src/aio_services.py`.

Current connectors:
- Open-Meteo Forecast API and Air Quality API
- USGS ComCat GeoJSON summary feeds
- GDELT DOC article index
- World Bank Indicators API

Time semantics:
- event_time: source-reported time an event occurred
- seen/published time: time supplied by publisher or index
- retrieved_at: time AIO fetched the response
- forecast: model output about future conditions
- historical: a past statistical observation

Future data adapters must declare their source documentation, licence, geography, authentication, quota, update cadence, parsing rules, cache TTL, failure behaviour and tests. The MVP fetches on demand with Streamlit caching; it is not a persistent scheduler or continuously running warehouse.
