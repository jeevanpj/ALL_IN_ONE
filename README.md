# ALL IN ONE

**The Entire World. One Platform.**

ALL IN ONE (AIO) is a unified global public-data intelligence workspace. Release 0.3 includes a simplified OAG airport-to-airport flight planner with direct and connecting itineraries, airport-name search and route maps; a RailRadar-powered station-to-station train planner; multi-mode road route estimates; and a port-to-port maritime explorer with live AIS vessel reports near selected ports. It also includes weather and air-quality model output, recent earthquake events, news, sports, global alerts and economic indicators.

> **Scope:** This is a working public-data MVP, not yet the complete global platform vision. Air includes OpenSky regional aircraft positions and OAG direct/connecting flight schedules and status where subscribed. Road routes are baseline OpenStreetMap estimates without live traffic. RailRadar provides station-to-station results and live running status when its key and telemetry are available. Water uses NGA port reference data and recent Facha.dev AIS reports around selected ports; the map line is a great-circle distance reference, not a navigable shipping lane, and AIS coverage depends on receivers. Live commercial airport boards, live road traffic, port-to-port voyage schedules, public webcams, external PostgreSQL, AI retrieval, knowledge graphs and forecasting models remain future integrations.

## Working modules

| Module | What it does | Provider | Data type |
|---|---|---|---|
| Command Center | Signal overview, earthquakes, Bengaluru weather, headlines, world GDP | USGS, Open-Meteo, Google News RSS, World Bank | Mixed |
| Global Map | Recent earthquake locations and configured city reference points | USGS, configured coordinates | Recent events/reference points |
| Global Alerts | Multi-hazard alerts for earthquakes, cyclones, floods, volcanoes, droughts and wildfires | GDACS | Provider-classified event alerts |
| Weather & Air | Current model conditions, seven-day forecast and air-quality values | Open-Meteo | Model output/forecast |
| Earthquakes | Time window, magnitude filter, event table and CSV export | USGS ComCat | Recent catalogue events |
| World News | Keyword search with publisher links and available thumbnails | Google News RSS | Headline metadata |
| Sports | Match scores and listed fixtures for cricket, football, basketball and tennis | SportScore | Provider match feed |
| Flight planner | One FROM/TO airport search with airport-name filtering, date, direct and connecting options, flight timings and itinerary map | OAG Flight Info v2, OAG Connections, OurAirports | Scheduled flight data; Connections are weekly refreshed; status only when supplied |
| Road planner | Search two places and view car, bicycle or walking route geometry, distance and baseline duration | OpenStreetMap Nominatim, FOSSGIS routing | Route estimate; no live traffic; motorcycle is a car-profile approximation |
| Rail journey planner | Search origin/destination stations with type-to-filter selectors; find trains by date/category and load selected-train live running status | RailRadar API | Timetable plus provider live signals; telemetry coverage varies |
| Water planner | Search two ports, view great-circle distance and map line, and inspect recent AIS vessel reports near both ports | NGA World Port Index, Facha.dev AIS | Port reference data and receiver-dependent AIS reports; not a navigable route or voyage schedule |
| India | India-focused weather, air quality, headlines, regional earthquakes, GDP/population and airport reference data | Open-Meteo, Google News RSS, USGS, World Bank, OurAirports | Mixed public data |
| World Economy | Annual GDP, population, inflation, unemployment and emissions indicators | World Bank | Historical annual statistics |
| Global Search | Search across locally saved dataset snapshots | AIO local database | Persisted records only |
| Data Storage | Local SQLite snapshots, ingestion history, dataset preview and CSV export | AIO local database | Persisted snapshots |
| Sources & Status | Provider registry and freshness/usage notes | Project registry | Configuration metadata |

## Technology and architecture

- Python and Streamlit for the unified dashboard.
- Requests for public REST APIs.
- Pandas for normalization and tabular analysis.
- PyDeck for the map visualization.
- PostgreSQL starter schema in `sql/aio_database_schema.sql` for the next persistence phase.
- Local collector in `src/aio_live_data_collector.py` for raw JSON archives and processed CSV snapshots.

The dashboard groups related views under a small set of workspaces in the sidebar. The dashboard's general connectors are separated into `src/aio_services.py`; OAG and OpenSky aviation connectors live in `src/aio_aviation.py`; maritime port and AIS adapters live in `src/aio_maritime.py`. Global multi-hazard alerts are supplied by GDACS and stored with the other local snapshots. Road route estimates use OpenStreetMap place search and the public OSRM demo routing service; rail station discovery queries OpenStreetMap through Overpass. These public services have usage policies and availability limits. Global Search queries locally saved SQLite snapshots and does not issue a provider-wide live search. `src/aio_storage.py` stores manually triggered snapshots in a local SQLite database and records every collection attempt. It is not a continuously running scheduler. Local SQLite persists between local runs; Streamlit Cloud filesystems can be temporary, so durable hosted storage requires an external database.

## Run locally on Windows

From the project folder in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

If PowerShell activation is blocked, use Command Prompt:

```bat
.venv\Scripts\activate.bat
```

To run the separate local collector:

```powershell
python src/aio_live_data_collector.py
```

It saves original JSON responses under `data/raw/`, processed CSV snapshots under `data/processed/`, and execution logs under `logs/`. Run it manually or configure a scheduler yourself; local collection only happens while the machine and network are available.

## Deploy on Streamlit Community Cloud

1. Sign in to Streamlit Community Cloud with GitHub.
2. Create an app from repository `jeevanpj/ALL_IN_ONE`, branch `main`, main file `app.py`.
3. Deploy. The release 0.1 public connectors do not require API keys.
4. After deployment, add the public app URL to the portfolio project entry.

GitHub repository hosting does not automatically create a live dashboard URL; a separate app deployment is required.

## Provider and data notes

- **Open-Meteo:** weather and air-quality model APIs. Review [terms](https://open-meteo.com/en/terms) and [documentation](https://open-meteo.com/en/docs). The free API is for permitted non-commercial use under published terms; evaluate commercial access before commercial deployment.
- **USGS:** official [GeoJSON summary feeds](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php). Event time is distinct from AIO retrieval time.
- **Google News RSS:** headline search and publisher links. Google News RSS is intended for personal, non-commercial use; review applicable terms before commercial use. AIO does not reproduce full articles.
- **SportScore:** [Sports API](https://sportscore.com/developers/) for cricket, football, basketball and tennis match listings and scores. The provider requires visible dofollow attribution, states approximately 10,000 requests per 24 hours per IP and 60-second edge caching; match coverage varies by competition.
- **World Bank:** [Indicators API](https://datahelpdesk.worldbank.org/knowledgebase/topics/125589-developer-information). Values are annual and may be published with a reporting delay.
- **OAG aviation APIs:** The simplified By Air workspace uses one airport-to-airport search powered by Flight Info v2 (`OAG_FLIGHT_INFO_SUBSCRIPTION_KEY`) and Flight Info Connections (`OAG_CONNECTIONS_SUBSCRIPTION_KEY`), with airport-name autocomplete, date-based direct flights, connecting itineraries, flight timings and a scheduled route map. Master Data (`OAG_MASTER_DATA_SUBSCRIPTION_KEY`) remains available in the service layer without a separate user-facing tab. Configure secrets in Streamlit Cloud, never in Git. See [OAG aviation integration guide](docs/OAG_AVIATION_INTEGRATION.md).
- **OpenSky Network:** [official REST API](https://openskynetwork.github.io/opensky-api/rest.html) provides ADS-B/Mode S-derived aircraft state vectors and an experimental track endpoint. Anonymous access has daily credit limits; AIO requests bounded regions and caches results. Coverage depends on receiver visibility. OpenSky explicitly does not provide commercial schedules, delays or equivalent airport-board data. Its airport arrivals/departures endpoints are batch-updated and historical, not live.
- **OurAirports:** airport reference information only; not operational status.
- **OpenStreetMap Nominatim / Overpass:** place geocoding and mapped railway station reference data. Follow the [Nominatim usage policy](https://operations.osmfoundation.org/policies/nominatim/) and Overpass instance usage limits; do not automate bulk geocoding.
- **RailRadar:** station directory, trains-between-stations search and selected-train live running status use the `RAILRADAR_API_KEY` Streamlit secret. Add `RAILRADAR_API_KEY = "rg_..."` in Streamlit Cloud → App settings → Secrets; never put the key in GitHub or source code. The free tier currently lists 100 requests per month and 10 per minute. Station directory results are cached for 24 hours; train searches for 60 seconds. Live tracking is a separate request. See [RailRadar quickstart](https://railradar.in/docs/quickstart), [station lookup](https://railradar.in/docs/station-lookup), [trains between stations](https://railradar.in/docs/trains-between-stations) and [live tracking](https://railradar.in/docs/live-train-status).
- **OpenStreetMap routing profiles:** FOSSGIS public car, bicycle and foot profiles provide route geometry and baseline durations; no live traffic or guaranteed road-closure/toll data. Motorcycle uses the car profile as an approximation. Public endpoints have usage limits and no production SLA.
- **Maritime:** NGA World Port Index supplies searchable port reference records. Facha.dev's public AIS radius endpoint supplies recent vessel reports within 100 km of each selected port. The API documents IP-based rate limits; AIO caches vessel queries for two minutes. The route line is a great-circle distance reference only. See [maritime integration guide](docs/MARITIME_INTEGRATION.md).
- **Basemap:** CARTO-hosted style. Review the provider's current tile/style usage terms before scaling; do not assume unlimited free map tile access.

Cache durations reduce duplicate requests (weather 15 minutes, earthquakes 2 minutes, news 10 minutes, sports 1 minute, air quality 30 minutes, World Bank 24 hours). Cache TTL is not a promise of provider freshness or uptime.

## Repository structure

```text
ALL_IN_ONE/
├── app.py
├── requirements.txt
├── requirements-dev.txt
├── README.md
├── .env.example
├── .gitignore
├── .streamlit/config.toml
├── config/ (settings and source registry)
├── data/ (raw, processed, manifests and samples)
├── docs/ (architecture, dictionary and roadmap)
├── logs/
├── reports/
├── sql/aio_database_schema.sql
├── src/ (API services and local collector)
└── tests/
```

## Local data storage

The **Data Storage** page creates `data/aio_platform.db` automatically. Choose **Collect and save connected datasets** to fetch and save snapshots. The page shows ingestion runs, saved dataset previews and CSV exports. The database is excluded from Git by `.gitignore`; do not commit collected data. Set `AIO_DATABASE_PATH` to choose another local database file. The next scaling step is an externally hosted PostgreSQL database for durable cloud storage.

## Tests

Install development dependencies and run the adapter contract tests:

```powershell
pip install -r requirements-dev.txt
pytest -q
```

GitHub Actions runs these tests on pushes to `main` and pull requests.

## Integrity and security

- Never commit provider credentials, access tokens, passwords or private information.
- Distinguish event time, published/seen time and retrieval time.
- Label forecast and model-derived values accurately.
- Never fabricate aircraft, vessel, webcam, news or market data.
- Add future integrations only after checking data coverage, provider access, licence, attribution and rate limits.

See [Architecture](docs/ARCHITECTURE.md), [Data dictionary](docs/DATA_DICTIONARY.md) and [Roadmap](docs/ROADMAP.md).

## Scheduled local collection on Windows

A retry-aware scheduled collector is available at `src/aio_scheduled_collector.py`. Run `run_aio_collection.bat` manually first, then follow [the Windows Task Scheduler guide](docs/SCHEDULED_COLLECTION_WINDOWS.md) to create a daily task. It writes to the same local SQLite database used by the Data Storage page and logs to `logs/aio_scheduled_collector.log`. The computer must be awake and online at the scheduled time. This local database is separate from Streamlit Community Cloud storage.

