# Data dictionary

## Weather
`city`, `latitude`, `longitude`, `temperature` (°C), `feels_like` (°C), `humidity` (%), `wind_speed` (km/h), `precipitation` (mm), provider local `time`, AIO `retrieved_at`, daily forecast values.

## Earthquake
`event_id`, `time_utc` (source event time), `magnitude`, `place`, `longitude`, `latitude`, `depth_km`, `status`, original USGS `url`, `tsunami`.

## News index
`title`, original publisher `url`, `domain`, `seendate`, `language`, `sourcecountry`, AIO `retrieved_at`.

## Economy
Annual `year`, `value`, `country`, `indicator` and AIO `retrieved_at`. Annual indicator values are not intraday market prices.
