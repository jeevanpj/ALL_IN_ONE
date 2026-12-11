# AIO Maritime Integration

The Transport → By Water workspace combines a public port directory with recent AIS vessel reports.

## Port directory

- Provider: NGA World Port Index
- Endpoint: `https://vcps.nga.mil/nauticalpubs-feature/rest/services/WPI/World_Port_Index_Viewer/FeatureServer/0/query`
- Fields used: port name, country, latitude, longitude, harbour size and harbour type.
- Cache: 24 hours.
- No API key is required by the public feature service.

The directory is used for searchable origin and destination port selectors.

## Vessel positions

- Provider: Facha.dev public AIS API
- Endpoint: `GET https://api.facha.dev/v1/ship/radius/{latitude}/{longitude}/{radius_km}`
- Authentication: no API key documented for this public endpoint.
- Search radius in AIO: 100 km around each selected port.
- Cache: 120 seconds.
- The public API documents an IP-based limit of 20 ship requests per 60 seconds.

AIO queries the origin and destination areas and shows the returned vessel name, MMSI/IMO where supplied, vessel type, speed, course, destination and report timestamp. Position freshness and coverage depend on the AIS receiver network. Crew-entered AIS destinations and ETA fields may be missing or stale.

## Route interpretation

AIO calculates great-circle distance between the two port coordinates and draws that reference line on the map. It is not a navigable sea lane, charted passage, shipping schedule, port-to-port voyage ETA or booking result. AIO does not infer ship departure times, arrival times or voyage duration.

## Official references

- [NGA World Port Index service](https://vcps.nga.mil/nauticalpubs-feature/rest/services/WPI/World_Port_Index_Viewer/FeatureServer)
- [Facha.dev API documentation](https://api-docs.facha.dev/)
