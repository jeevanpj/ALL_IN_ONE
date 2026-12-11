# OAG Aviation Integration

This guide describes the OAG aviation connectors in ALL IN ONE (AIO). The By Air screen is intentionally a single route-search experience: one origin, one destination and one date. It combines direct Flight Info results with available connecting itineraries, then shows the selected itinerary and airport route on a map. Master Data remains a backend reference integration rather than a separate user-facing search tab.

## Streamlit secrets

Add the three subscription keys in Streamlit Community Cloud → your app → Manage app → Settings → Secrets:

```toml
OAG_FLIGHT_INFO_SUBSCRIPTION_KEY = "your-flight-info-key"
OAG_CONNECTIONS_SUBSCRIPTION_KEY = "your-connections-key"
OAG_MASTER_DATA_SUBSCRIPTION_KEY = "your-master-data-key"
```

Never put real keys in source code, GitHub, screenshots, issue reports or chat messages. If a key is exposed, rotate it in the OAG portal.

## Features and endpoints

| AIO feature | OAG API endpoint | Purpose |
|---|---|---|
| Find flights | `GET /flight-instances/` | Individual flight schedules/status for an airport pair and date |
| Connections | `GET /connections` | Weekly refreshed passenger/cargo connection records |
| Master Data – Airports | `GET /locations` | Airport codes, names, country, coordinates and time-zone reference fields |
| Master Data – Airlines | `GET /carriers` | Airline codes, names, domicile and alliance reference fields |
| Master Data – Aircraft | `GET /equipment` | Aircraft/equipment codes and type reference fields |

The Flight Info v2 request uses `DepartureDateTime`, `ArrivalDateTime`, `DepartureAirport`, `ArrivalAirport`, `CodeType` and `version=v2`.

The Connections request uses `DepartureAirport`, `ArrivalAirport`, `DepartureDate` and `ToDate`. AIO requests one travel date at a time and caps the response at 10 records.

Master Data uses `AirportCode`, `CarrierCode` or `AircraftCode`, with `CodeType` and `Limit=1`. The free-tier Master Data response cap is one record per call. Carrier code standards are IATA or ICAO; airport and equipment lookups also accept FAA.

## Important access note

OAG's documentation states that the Master Data locations, carriers and equipment endpoints are separately sold/subscribed. A Master Data key may not automatically include all three endpoint entitlements. An HTTP 401/403 response should be treated as an access/subscription issue until OAG confirms the entitlement.

## Published free-tier allowances

OAG currently publishes these free-tier allowances, which reset every 30 days from subscription creation:

- Flight Info: 1,000 calls; up to 10 results per call.
- Flight Info Connections: 1,000 calls; up to 10 results per call.
- Master Data: 100 calls; up to 1 result per call.

Always verify the limits displayed in your own OAG Subscriptions page. AIO only makes OAG requests after a user submits a search; cached results reduce repeated calls.

## Data interpretation

- Flight Info schedules/status and OpenSky aircraft positions are different data products. A scheduled flight is not proof that an aircraft is currently airborne.
- Connections are weekly-refreshed itinerary possibilities, not live seat availability, ticket prices or booking confirmations.
- Master Data is reference information, not operational flight status.
- AIO reports provider errors rather than inventing results. Empty results may mean no match, coverage limits or query filters; HTTP 401/403 commonly indicates key or entitlement issues, and 429 indicates rate limiting.
- Live OAG calls have not been validated with the user's private keys in this repository workflow. Complete a controlled manual test in the deployed app before describing the connectors as production-verified.

## Official references

- [OAG Developer Portal](https://developers.oag.com/)
- [OAG Flight Explorer and example API requests](https://developers.oag.com/guides/flight-explorer)
- [OAG API catalogue](https://developers.oag.com/apis)
- [OAG Master Data response fields and request parameters](https://knowledge.oag.com/docs/master-data-api-response-layout-descriptions)
- [OAG Connections response fields](https://knowledge.oag.com/docs/flight-info-connections-api-response-layout-descriptions-1)
