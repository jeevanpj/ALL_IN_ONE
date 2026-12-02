from src.aio_services import CITY_CATALOG, source_registry

def test_city_coordinates_are_valid():
    for city, (lat, lon) in CITY_CATALOG.items():
        assert city and -90 <= lat <= 90 and -180 <= lon <= 180

def test_provider_registry_contains_connected_and_planned_sources():
    status = {row[0]: row[4] for row in source_registry()}
    assert status["Open-Meteo Forecast"] == "Connected"
    assert status["OpenSky Network"] == "Planned"
