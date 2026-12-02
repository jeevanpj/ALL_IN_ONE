"""Smoke and contract tests for AIO public-data adapters."""
import pandas as pd
from src import aio_services as svc


def test_city_catalog_coordinates_are_valid():
    assert svc.CITY_CATALOG
    for city, (lat, lon) in svc.CITY_CATALOG.items():
        assert city and -90 <= lat <= 90 and -180 <= lon <= 180


def test_source_registry_distinguishes_planned_connectors():
    rows = svc.source_registry()
    assert any(r[0] == "USGS ComCat" and r[-1] == "Connected" for r in rows)
    assert any(r[0] == "GDELT DOC API" and "rate-limited" in r[-1].lower() for r in rows)
    assert any(r[0] == "OpenSky Network" and r[-1] == "Planned" for r in rows)


def test_earthquake_normalization(monkeypatch):
    payload = {"metadata": {"generated": 1770000000000}, "features": [{
        "id": "test-event",
        "properties": {"time": 1770000000000, "mag": 4.2, "place": "Test location",
                       "status": "reviewed", "url": "https://example.com/event", "tsunami": 0},
        "geometry": {"coordinates": [77.5, 12.9, 10.0]},
    }]}
    monkeypatch.setattr(svc, "_json", lambda *args, **kwargs: payload)
    svc.get_earthquakes.clear()
    df = svc.get_earthquakes("day")
    assert isinstance(df, pd.DataFrame) and len(df) == 1
    assert df.iloc[0]["event_id"] == "test-event"
    assert df.iloc[0]["latitude"] == 12.9
    assert df.attrs["retrieved_at"]
    svc.get_earthquakes.clear()


def test_unknown_city_is_not_silently_substituted():
    assert svc.get_weather("Not A City") is None


def test_news_timespan_validation(monkeypatch):
    captured = {}
    def fake_json(url, params=None):
        captured.update(params or {})
        return {"articles": []}
    monkeypatch.setattr(svc, "_json", fake_json)
    svc.get_news.clear()
    assert svc.get_news("global", 5, "invalid") == []
    assert captured["timespan"] == "24h"
    svc.get_news.clear()
