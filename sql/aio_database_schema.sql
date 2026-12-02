BEGIN;
CREATE SCHEMA IF NOT EXISTS aio;
COMMENT ON SCHEMA aio IS 'ALL IN ONE public information platform';

CREATE TABLE IF NOT EXISTS aio.data_sources (
  source_id VARCHAR(50) PRIMARY KEY,
  source_name VARCHAR(200) NOT NULL,
  domain VARCHAR(100) NOT NULL,
  source_type VARCHAR(50) NOT NULL,
  base_url TEXT NOT NULL,
  authentication VARCHAR(100),
  update_character VARCHAR(200),
  licence_notes TEXT,
  is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
  created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS aio.ingestion_runs (
  run_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  source_id VARCHAR(50) REFERENCES aio.data_sources(source_id),
  dataset_id VARCHAR(100) NOT NULL,
  started_at_utc TIMESTAMPTZ NOT NULL,
  finished_at_utc TIMESTAMPTZ,
  run_status VARCHAR(20) NOT NULL CHECK(run_status IN ('RUNNING','SUCCESS','PARTIAL','FAILED')),
  records_received BIGINT NOT NULL DEFAULT 0 CHECK(records_received >= 0),
  records_inserted BIGINT NOT NULL DEFAULT 0 CHECK(records_inserted >= 0),
  error_message TEXT,
  raw_file_path TEXT,
  processed_file_path TEXT
);
CREATE INDEX IF NOT EXISTS idx_ingestion_source_started ON aio.ingestion_runs(source_id,started_at_utc DESC);

CREATE TABLE IF NOT EXISTS aio.weather_forecasts (
  weather_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  city_id VARCHAR(50) NOT NULL,
  city_name VARCHAR(150) NOT NULL,
  country VARCHAR(100),
  latitude NUMERIC(9,6) NOT NULL CHECK(latitude BETWEEN -90 AND 90),
  longitude NUMERIC(9,6) NOT NULL CHECK(longitude BETWEEN -180 AND 180),
  forecast_time TIMESTAMPTZ NOT NULL,
  temperature_c NUMERIC(7,2),
  humidity_pct NUMERIC(7,2),
  apparent_temperature_c NUMERIC(7,2),
  precipitation_mm NUMERIC(10,3),
  wind_speed_kmh NUMERIC(10,3),
  source_id VARCHAR(50) NOT NULL REFERENCES aio.data_sources(source_id),
  source_url TEXT NOT NULL,
  collected_at_utc TIMESTAMPTZ NOT NULL,
  data_kind VARCHAR(20) NOT NULL DEFAULT 'FORECAST' CHECK(data_kind='FORECAST'),
  UNIQUE(city_id,forecast_time,source_id,collected_at_utc)
);
CREATE INDEX IF NOT EXISTS idx_weather_city_time ON aio.weather_forecasts(city_id,forecast_time DESC);

CREATE TABLE IF NOT EXISTS aio.earthquake_events (
  event_id VARCHAR(100) PRIMARY KEY,
  magnitude NUMERIC(5,2),
  place TEXT,
  event_time_utc TIMESTAMPTZ,
  longitude NUMERIC(10,6) CHECK(longitude BETWEEN -180 AND 180),
  latitude NUMERIC(10,6) CHECK(latitude BETWEEN -90 AND 90),
  depth_km NUMERIC(10,3),
  event_url TEXT,
  event_status VARCHAR(50),
  source_id VARCHAR(50) NOT NULL REFERENCES aio.data_sources(source_id),
  source_url TEXT NOT NULL,
  collected_at_utc TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_earthquake_time ON aio.earthquake_events(event_time_utc DESC);
CREATE INDEX IF NOT EXISTS idx_earthquake_magnitude ON aio.earthquake_events(magnitude DESC);

CREATE OR REPLACE VIEW aio.v_latest_ingestion AS
SELECT DISTINCT ON (source_id) source_id,dataset_id,started_at_utc,finished_at_utc,run_status,records_received,records_inserted,error_message
FROM aio.ingestion_runs ORDER BY source_id,started_at_utc DESC;

COMMIT;
