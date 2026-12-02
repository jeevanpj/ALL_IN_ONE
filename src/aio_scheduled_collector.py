#!/usr/bin/env python3
"""Scheduled local collector for ALL IN ONE.

Run with: python -m src.aio_scheduled_collector
The computer must be awake and connected to the internet at run time.
"""
from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import pandas as pd

from src import aio_storage
from src.aio_services import (
    CITY_CATALOG,
    SPORTS,
    get_air_quality,
    get_earthquakes,
    get_news,
    get_sports_matches,
    get_weather,
    get_world_bank_indicator,
)

ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = ROOT / "logs"
LOG_FILE = LOG_DIR / "aio_scheduled_collector.log"
MAX_ATTEMPTS = 3
RETRY_DELAY_SECONDS = 10


def configure_logging() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def as_records(value: Any) -> list[dict[str, Any]]:
    """Convert supported connector outputs into JSON-ready dictionaries."""
    if isinstance(value, pd.DataFrame):
        return value.astype(object).where(pd.notna(value), None).to_dict("records")
    if isinstance(value, dict):
        return [value]
    if isinstance(value, list):
        return [dict(row) for row in value if isinstance(row, dict)]
    return []


def collect_one(
    dataset_id: str,
    source_name: str,
    fetch: Callable[[], Any],
    source_url: str,
    data_kind: str,
) -> dict[str, Any]:
    """Retry empty or failed connector calls, then persist the final result."""
    value: Any = None
    last_error = None

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            value = fetch()
            records = as_records(value)
            if records:
                break
            last_error = "Provider returned no records"
            logging.warning(
                "%s returned no records (attempt %s/%s)",
                dataset_id, attempt, MAX_ATTEMPTS,
            )
        except Exception as exc:  # keep one provider from stopping the whole run
            last_error = f"{type(exc).__name__}: {exc}"
            logging.exception(
                "%s failed (attempt %s/%s)",
                dataset_id, attempt, MAX_ATTEMPTS,
            )
        if attempt < MAX_ATTEMPTS:
            time.sleep(RETRY_DELAY_SECONDS * attempt)

    records = as_records(value)
    result = aio_storage.save_dataset(
        dataset_id=dataset_id,
        source_name=source_name,
        records=records,
        source_url=source_url,
        data_kind=data_kind,
    )

    if result["run_status"] == "FAILED" and last_error:
        logging.error("%s storage failed: %s", dataset_id, result["error_message"])
    elif not records:
        logging.warning("%s saved as EMPTY after retries: %s", dataset_id, last_error)
    else:
        logging.info(
            "%s saved %s records from %s",
            dataset_id, result["records_saved"], source_name,
        )
    return result


def run_collection() -> list[dict[str, Any]]:
    aio_storage.initialize_database()
    results: list[dict[str, Any]] = []

    for city in CITY_CATALOG:
        slug = city.lower().replace(" ", "_")
        results.append(collect_one(
            f"weather_{slug}", "Open-Meteo Forecast",
            lambda city=city: get_weather(city),
            "https://open-meteo.com/", "MODEL_CURRENT_AND_FORECAST",
        ))
        results.append(collect_one(
            f"air_quality_{slug}", "Open-Meteo Air Quality",
            lambda city=city: get_air_quality(city),
            "https://open-meteo.com/", "MODEL_OUTPUT",
        ))

    results.append(collect_one(
        "earthquakes_day", "USGS ComCat",
        lambda: get_earthquakes("day"),
        "https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php",
        "OBSERVED_EVENT_CATALOGUE",
    ))
    results.append(collect_one(
        "world_news", "Google News RSS",
        lambda: get_news("world", 30, "24h"),
        "https://news.google.com/", "HEADLINE_METADATA",
    ))

    for sport_key in SPORTS.values():
        results.append(collect_one(
            f"sports_{sport_key}", "SportScore",
            lambda sport_key=sport_key: get_sports_matches(sport_key, 30),
            "https://sportscore.com/", "MATCH_SCORE_AND_FIXTURE",
        ))

    results.append(collect_one(
        "world_gdp_annual", "World Bank",
        lambda: get_world_bank_indicator("WLD", "NY.GDP.MKTP.CD", full=True),
        "https://data.worldbank.org/indicator/NY.GDP.MKTP.CD",
        "ANNUAL_HISTORICAL_INDICATOR",
    ))
    return results


def main() -> int:
    configure_logging()
    started = datetime.now(timezone.utc)
    logging.info("AIO scheduled collection started at %s", started.isoformat())
    try:
        results = run_collection()
        saved = sum(item.get("records_saved", 0) for item in results)
        failed = sum(item.get("run_status") == "FAILED" for item in results)
        empty = sum(item.get("run_status") == "EMPTY" for item in results)
        logging.info(
            "AIO collection finished: datasets=%s saved_records=%s empty_runs=%s failed_runs=%s",
            len(results), saved, empty, failed,
        )
        print(
            f"AIO collection complete. Datasets: {len(results)} | "
            f"Records saved: {saved} | Empty: {empty} | Failed: {failed}"
        )
        return 1 if failed else 0
    except Exception:
        logging.exception("AIO scheduled collection stopped unexpectedly")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
