# Data dictionary

## Weather forecast
| Field | Meaning |
|---|---|
| city | Configured location label |
| latitude / longitude | Coordinates sent to Open-Meteo |
| time | Provider current-model timestamp |
| temperature | 2 m air-temperature model value, °C |
| feels_like | Apparent temperature model value, °C |
| humidity | Relative humidity, % |
| wind_speed | 10 m wind speed, km/h |
| precipitation | Current precipitation model value, mm |
| daily | Seven-day forecast records |
| retrieved_at | Time AIO obtained the response |

## Earthquake event
| Field | Meaning |
|---|---|
| event_id | USGS event identifier |
| time_utc | Source-reported event time in UTC |
| magnitude | Reported event magnitude |
| place | USGS place description |
| longitude / latitude | Event coordinates |
| depth_km | Event depth in kilometres |
| status | Provider review status |
| url | Original USGS event page |
| tsunami | USGS tsunami flag |
| retrieved_at | AIO retrieval timestamp in response metadata |

## News index
Article title, source URL, publisher domain, GDELT seen date, language and source country where supplied. A seen date is not guaranteed to be the original publication timestamp.

## World Bank indicators
Country/economy, indicator label, year, value and retrieval timestamp. Annual historical series, not real-time market feeds.

## Air quality
European AQI, PM2.5 and PM10 from Open-Meteo's air-quality model product; provider timestamp and AIO retrieval timestamp.

## Sports match feed
| Field | Meaning |
|---|---|
| sport | Sport key: cricket, football, basketball or tennis |
| home / away | Team or player names supplied by SportScore |
| home_score / away_score | Provider score strings; format varies by sport |
| status / status_text | Provider match state and display label |
| time | Provider-supplied match timestamp, including its timezone offset when supplied |
| competition | Competition or tournament name |
| home_logo / away_logo | Provider-supplied team/player artwork URLs |
| url | Match detail page on SportScore |
| provider_updated_at | Provider's feed update timestamp |
| retrieved_at | Time AIO fetched the response |

Match availability and live coverage vary by sport and competition. The Sports page links to SportScore and includes the required visible attribution.
