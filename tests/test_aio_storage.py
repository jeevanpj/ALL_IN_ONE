"""Tests for the AIO local-first persistence layer."""
import json
from pathlib import Path

from src import aio_storage as storage


def test_initialize_database_and_empty_summary(tmp_path, monkeypatch):
    monkeypatch.setenv("AIO_DATABASE_PATH", str(tmp_path / "aio_test.db"))
    storage.initialize_database()
    summary = storage.storage_summary()
    assert summary == {"runs": 0, "records": 0, "datasets": 0}


def test_save_dataset_records_and_run_history(tmp_path, monkeypatch):
    monkeypatch.setenv("AIO_DATABASE_PATH", str(tmp_path / "aio_test.db"))
    result = storage.save_dataset(
        "earthquakes_day",
        "USGS",
        [{"event_id": "usgs-test-1", "magnitude": 3.4, "place": "Test location"}],
        "https://earthquake.usgs.gov/",
        "OBSERVED_EVENT",
    )
    assert result["run_status"] == "SUCCESS"
    assert result["records_saved"] == 1
    assert storage.storage_summary() == {"runs": 1, "records": 1, "datasets": 1}
    saved = storage.read_saved_records("earthquakes_day")
    assert saved[0]["payload"]["event_id"] == "usgs-test-1"
    assert saved[0]["source_name"] == "USGS"
    assert storage.recent_runs()[0]["run_id"] == result["run_id"]


def test_empty_dataset_is_logged(tmp_path, monkeypatch):
    monkeypatch.setenv("AIO_DATABASE_PATH", str(tmp_path / "aio_test.db"))
    result = storage.save_dataset("news", "Google News RSS", [])
    assert result["run_status"] == "EMPTY"
    assert result["records_saved"] == 0
    assert storage.recent_runs()[0]["run_status"] == "EMPTY"


def test_payload_is_stored_as_valid_json(tmp_path, monkeypatch):
    monkeypatch.setenv("AIO_DATABASE_PATH", str(tmp_path / "aio_test.db"))
    storage.save_dataset("sample", "test", [{"value": 12}])
    records = storage.read_saved_records("sample")
    assert json.loads(json.dumps(records[0]["payload"]))["value"] == 12

def test_data_quality_report_flags_empty_and_duplicate_keys(tmp_path, monkeypatch):
    monkeypatch.setenv("AIO_DATABASE_PATH", str(tmp_path / "aio_test.db"))
    storage.save_dataset(
        "sample",
        "test source",
        [{"id": "same", "value": 1}, {"id": "same", "value": 2}, {}],
    )
    report = storage.data_quality_report()
    assert len(report) == 1
    assert report[0]["dataset_id"] == "sample"
    assert report[0]["duplicate_keys"] == 1
    assert report[0]["empty_payloads"] == 1
    assert report[0]["missing_source_urls"] == 3
    assert report[0]["quality_status"] == "CHECK"



def test_search_saved_records_finds_payload_and_respects_dataset_filter(tmp_path, monkeypatch):
    monkeypatch.setenv("AIO_DATABASE_PATH", str(tmp_path / "aio_test.db"))
    storage.save_dataset(
        "world_news", "Google News RSS",
        [{"title": "India launches a new space mission", "country": "India"}],
        "https://news.google.com/", "HEADLINE_METADATA",
    )
    storage.save_dataset(
        "earthquakes_day", "USGS ComCat",
        [{"event_id": "eq-1", "place": "Near Bengaluru"}],
        "https://earthquake.usgs.gov/", "OBSERVED_EVENT",
    )

    all_matches = storage.search_saved_records("India")
    assert len(all_matches) == 1
    assert all_matches[0]["dataset_id"] == "world_news"
    assert all_matches[0]["payload"]["country"] == "India"

    filtered = storage.search_saved_records("India", dataset_id="earthquakes_day")
    assert filtered == []
    assert storage.search_saved_records("   ") == []
