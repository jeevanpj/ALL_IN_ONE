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
    assert any(r[0] == "OpenSky Network" and "connected" in r[-1].lower() for r in rows)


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
    class FakeResponse:
        content = b"<rss><channel></channel></rss>"
        def raise_for_status(self):
            return None

    captured = {}
    def fake_get(url, params=None, **kwargs):
        captured.update(params or {})
        return FakeResponse()

    monkeypatch.setattr(svc.requests, "get", fake_get)
    svc.get_news.clear()
    assert svc.get_news("global", 5, "invalid") == []
    assert "when:1d" in captured["q"]
    svc.get_news.clear()


def test_sports_matches_normalization(monkeypatch):
    payload = {
        "updated": "2026-12-02T15:00:00+00:00",
        "matches": [{
            "home": "India", "away": "Australia", "home_score": "180/4",
            "away_score": "175/8", "status": "finished", "status_text": "Finished",
            "time": "2026-12-02T10:00:00+00:00", "competition": "Test Series",
            "home_logo": "https://example.com/india.png",
            "away_logo": "https://example.com/australia.png",
            "url": "/cricket/match/india-vs-australia/"
        }]
    }
    monkeypatch.setattr(svc, "_json", lambda *args, **kwargs: payload)
    svc.get_sports_matches.clear()
    rows = svc.get_sports_matches("cricket", 10)
    assert len(rows) == 1
    assert rows[0]["home"] == "India"
    assert rows[0]["url"] == "https://sportscore.com/cricket/match/india-vs-australia/"
    assert rows[0]["provider"] == "SportScore"
    svc.get_sports_matches.clear()


def test_sports_invalid_type_falls_back_safely(monkeypatch):
    captured = {}
    monkeypatch.setattr(svc, "_json", lambda url, params, timeout: captured.update(params) or {"matches": []})
    svc.get_sports_matches.clear()
    assert svc.get_sports_matches("unknown", 10) == []
    assert captured["sport"] == "cricket"
    svc.get_sports_matches.clear()


def test_disaster_alert_normalization(monkeypatch):
    payload = {
        "features": [{
            "id": "event-1",
            "properties": {
                "eventtype": "TC", "eventid": 123, "name": "Test cyclone",
                "alertlevel": "Orange", "country": "Example Country",
                "fromdate": "2026-12-01", "todate": "2026-12-05",
            },
            "geometry": {"type": "Point", "coordinates": [77.5, 12.9]},
        }]
    }
    monkeypatch.setattr(svc, "_json", lambda *args, **kwargs: payload)
    svc.get_disaster_alerts.clear()
    rows = svc.get_disaster_alerts(30)
    assert len(rows) == 1
    assert rows.iloc[0]["event_type"] == "TC"
    assert rows.iloc[0]["alert_level"] == "Orange"
    assert rows.iloc[0]["latitude"] == 12.9
    assert "gdacs.org/report.aspx" in rows.iloc[0]["url"]
    svc.get_disaster_alerts.clear()


def test_disaster_alert_api_failure_returns_empty_frame(monkeypatch):
    def fail(*args, **kwargs):
        raise svc.requests.Timeout("provider timeout")
    monkeypatch.setattr(svc, "_json", fail)
    svc.get_disaster_alerts.clear()
    rows = svc.get_disaster_alerts(30)
    assert isinstance(rows, pd.DataFrame)
    assert rows.empty
    svc.get_disaster_alerts.clear()



def test_geocode_place_normalizes_result(monkeypatch):
    payload = [{
        "name": "Bengaluru",
        "display_name": "Bengaluru, Karnataka, India",
        "lat": "12.9716",
        "lon": "77.5946",
        "osm_type": "relation",
        "osm_id": "123",
    }]
    monkeypatch.setattr(svc, "_json", lambda *args, **kwargs: payload)
    svc.geocode_place.clear()
    result = svc.geocode_place("Bengaluru")
    assert result["latitude"] == 12.9716
    assert result["longitude"] == 77.5946
    assert result["display_name"].endswith("India")
    svc.geocode_place.clear()


def test_road_route_returns_distance_duration_and_geometry(monkeypatch):
    def fake_geocode(place):
        return {
            "name": place, "display_name": place,
            "latitude": 12.0 if place == "Start" else 13.0,
            "longitude": 77.0 if place == "Start" else 78.0,
        }
    payload = {"routes": [{
        "distance": 125000,
        "duration": 9000,
        "geometry": {"coordinates": [[77.0, 12.0], [77.5, 12.5], [78.0, 13.0]]},
    }]}
    monkeypatch.setattr(svc, "geocode_place", fake_geocode)
    monkeypatch.setattr(svc, "_json", lambda *args, **kwargs: payload)
    svc.get_road_route.clear()
    result = svc.get_road_route("Start", "Finish")
    assert result["distance_km"] == 125
    assert result["duration_minutes"] == 150
    assert len(result["coordinates"]) == 3
    svc.get_road_route.clear()


def test_rail_station_search_normalizes_overpass_elements(monkeypatch):
    def fake_geocode(place):
        return {"latitude": 12.9, "longitude": 77.6}
    payload = {"elements": [
        {"type": "node", "id": 42, "lat": 12.91, "lon": 77.61,
         "tags": {"name": "Central Station", "railway": "station", "operator": "Example Rail"}}
    ]}
    monkeypatch.setattr(svc, "geocode_place", fake_geocode)
    monkeypatch.setattr(svc, "_json", lambda *args, **kwargs: payload)
    svc.get_nearby_rail_stations.clear()
    frame = svc.get_nearby_rail_stations("Example City", 10000)
    assert len(frame) == 1
    assert frame.iloc[0]["name"] == "Central Station"
    assert "openstreetmap.org/node/42" in frame.iloc[0]["map_url"]
    svc.get_nearby_rail_stations.clear()



def test_railradar_station_directory_normalizes_dictionary(monkeypatch):
    monkeypatch.setattr(svc, "_railradar_request", lambda *args, **kwargs: {
        "data": {"NDLS": "New Delhi", "MMCT": "Mumbai Central"}, "error": None
    })
    monkeypatch.setattr(svc, "_railradar_api_key", lambda: "test-key")
    svc._get_railradar_station_directory_cached.clear()
    result = svc.get_railradar_station_directory()
    assert len(result["stations"]) == 2
    assert {"code": "NDLS", "name": "New Delhi"} in result["stations"]
    svc._get_railradar_station_directory_cached.clear()


def test_railradar_trains_between_passes_live_and_date(monkeypatch):
    captured = {}
    def fake_request(path, params):
        captured["path"] = path
        captured["params"] = params
        return {"data": {"trains": [{"train": {"number": "12002"}}]}, "meta": {}, "error": None}
    monkeypatch.setattr(svc, "_railradar_request", fake_request)
    svc.get_railradar_trains_between.clear()
    result = svc.get_railradar_trains_between("NDLS", "MMCT", "2026-12-11", "Express", True, True)
    assert captured["path"].endswith("/NDLS/MMCT")
    assert captured["params"]["date"] == "2026-12-11"
    assert captured["params"]["live"] == "true"
    assert captured["params"]["category"] == "Express"
    assert result["data"]["trains"][0]["train"]["number"] == "12002"
    svc.get_railradar_trains_between.clear()


def test_road_route_selects_mode_profile(monkeypatch):
    urls = []
    def fake_geocode(place):
        return {"name": place, "display_name": place,
                "latitude": 12.0 if place == "Start" else 13.0,
                "longitude": 77.0 if place == "Start" else 78.0}
    def fake_json(url, params=None, timeout=None):
        urls.append(url)
        return {"routes": [{"distance": 1000, "duration": 600,
                            "geometry": {"coordinates": [[77, 12], [78, 13]]}}]}
    monkeypatch.setattr(svc, "geocode_place", fake_geocode)
    monkeypatch.setattr(svc, "_json", fake_json)
    svc.get_road_route.clear()
    bike = svc.get_road_route("Start", "Finish", "bicycle")
    assert "routed-bike" in urls[-1]
    assert bike["travel_mode"] == "bicycle"
    walk = svc.get_road_route("Start", "Finish", "walking")
    assert "routed-foot" in urls[-1]
    assert walk["travel_mode"] == "walking"
    svc.get_road_route.clear()
