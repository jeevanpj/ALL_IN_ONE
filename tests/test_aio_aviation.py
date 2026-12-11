"""Contract tests for the OAG Flight Info connector."""
from datetime import date
import requests
from src import aio_aviation as aviation


def test_oag_flight_search_uses_v2_route_query_and_product_key(monkeypatch):
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"data": [{
                "carrier": "AI", "flightNumber": "803",
                "departure": {"airport": "BOM", "time": {"local": "06:00"}},
                "arrival": {"airport": "BLR", "time": {"local": "07:50"}},
            }]}

    def fake_get(url, params=None, headers=None, timeout=None):
        captured.update({"url": url, "params": params, "headers": headers, "timeout": timeout})
        return FakeResponse()

    monkeypatch.setattr(aviation, "_oag_key", lambda product: "flight-info-test-key")
    monkeypatch.setattr(aviation.requests, "get", fake_get)
    aviation.search_route_flights.clear()
    result = aviation.search_route_flights("BOM", "BLR", date(2026, 12, 11))

    assert captured["url"] == "https://api.oag.com/flight-instances/"
    assert captured["params"]["DepartureAirport"] == "BOM"
    assert captured["params"]["ArrivalAirport"] == "BLR"
    assert captured["params"]["DepartureDateTime"] == "2026-12-11"
    assert captured["params"]["CodeType"] == "IATA"
    assert captured["params"]["version"] == "v2"
    assert captured["params"]["Content"] == "Status"
    assert captured["headers"]["Subscription-Key"] == "flight-info-test-key"
    assert result["flights"][0]["flightNumber"] == "803"
    aviation.search_route_flights.clear()


def test_oag_flight_search_reports_invalid_product_key(monkeypatch):
    class FakeResponse:
        status_code = 401

        def raise_for_status(self):
            raise requests.HTTPError("unauthorized", response=self)

    monkeypatch.setattr(aviation, "_oag_key", lambda product: "bad-key")
    monkeypatch.setattr(aviation.requests, "get", lambda *args, **kwargs: FakeResponse())
    aviation.search_route_flights.clear()
    result = aviation.search_route_flights("BOM", "BLR", date(2026, 12, 11))
    assert "HTTP 401" in result["error"]
    assert "OAG_FLIGHT_INFO_SUBSCRIPTION_KEY" in result["error"]
    aviation.search_route_flights.clear()


def test_oag_flight_search_rejects_same_airport():
    aviation.search_route_flights.clear()
    result = aviation.search_route_flights("BOM", "BOM", date(2026, 12, 11))
    assert result["flights"] == []
    assert result["error"]
    aviation.search_route_flights.clear()
