"""Contract tests for the AIO maritime data adapters."""
from src import aio_maritime as maritime


def test_great_circle_distance_and_path():
    distance = maritime.great_circle_distance_km(0, 0, 0, 1)
    assert 110 < distance < 112
    path = maritime.great_circle_path(0, 0, 0, 1, points=5)
    assert len(path) == 5
    assert path[0] == [0.0, 0.0]
    assert abs(path[-1][0] - 1.0) < 1e-6
    assert abs(path[-1][1]) < 1e-6


def test_world_ports_normalization(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"features": [{
                "attributes": {
                    "INDEX_NO": 123, "PORT_NAME": "Mumbai", "COUNTRY": "IN",
                    "LATITUDE": 18.94, "LONGITUDE": 72.84,
                    "HARBORSIZE": "L", "HARBORTYPE": "CB",
                }
            }]}

    monkeypatch.setattr(maritime.requests, "get", lambda *args, **kwargs: FakeResponse())
    maritime.get_world_ports.clear()
    ports = maritime.get_world_ports()
    assert len(ports) == 1
    assert ports.iloc[0]["PORT_NAME"] == "Mumbai"
    assert ports.iloc[0]["label"] == "Mumbai · IN"
    assert ports.attrs["retrieved_at"]
    maritime.get_world_ports.clear()


def test_live_vessel_normalization(monkeypatch):
    class FakeResponse:
        status_code = 200

        def raise_for_status(self):
            return None

        def json(self):
            return [{
                "mmsi": 123456789, "imoNumber": 9876543, "name": "TEST SHIP",
                "vesselType": "Cargo", "latitude": 18.95, "longitude": 72.85,
                "speedOverGround": 12.4, "courseOverGround": 91.0,
                "destination": "SINGAPORE", "timestamp": "2026-12-11T10:00:00Z",
            }]

    captured = {}
    def fake_get(url, **kwargs):
        captured["url"] = url
        return FakeResponse()

    monkeypatch.setattr(maritime.requests, "get", fake_get)
    maritime.get_live_vessels_near_port.clear()
    result = maritime.get_live_vessels_near_port(18.94, 72.84, 100)
    assert captured["url"].endswith("/ship/radius/18.94000/72.84000/100")
    assert result["vessels"][0]["name"] == "TEST SHIP"
    assert result["vessels"][0]["speed_knots"] == 12.4
    maritime.get_live_vessels_near_port.clear()
