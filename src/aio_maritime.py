"""Public maritime data adapters for AIO.

Port reference points come from the NGA World Port Index. Vessel positions
come from the public Facha.dev AIS endpoint and depend on receiver coverage.
"""
from datetime import datetime, timezone
import math
import requests
import pandas as pd
import streamlit as st

PORTS_QUERY_URLS = [
    "https://vcps.nga.mil/nauticalpubs-feature/rest/services/WPI/World_Port_Index_Viewer/MapServer/0/query",
    "https://vcps.nga.mil/nauticalpubs-feature/rest/services/WPI/World_Port_Index_Viewer/FeatureServer/0/query",
    "https://services.arcgis.com/hRUr1F8lE8Jq2uJo/arcgis/rest/services/World_Port_Index/FeatureServer/0/query",
]
AIS_API = "https://api.facha.dev/v1"
HEADERS = {"User-Agent": "ALL-IN-ONE-Global-Intelligence/0.3 (maritime data viewer)"}
TIMEOUT = 25


@st.cache_data(ttl=86400, show_spinner=False)
def get_world_ports():
    """Load the worldwide port directory, trying the NGA map and feature services."""
    last_error = "No port data was returned by the configured sources."
    for endpoint in PORTS_QUERY_URLS:
        rows = []
        try:
            offset = 0
            page_size = 2000
            while offset < 12000:
                response = requests.get(
                    endpoint,
                    params={
                        "where": "1=1",
                        "outFields": "*",
                        "returnGeometry": "false",
                        "resultRecordCount": page_size,
                        "resultOffset": offset,
                        "f": "json",
                    },
                    headers=HEADERS,
                    timeout=TIMEOUT,
                )
                response.raise_for_status()
                payload = response.json() or {}
                if payload.get("error"):
                    detail = payload["error"].get("message", "ArcGIS query error")
                    raise ValueError(str(detail))
                features = payload.get("features") or []
                page = [item.get("attributes", {}) for item in features if isinstance(item, dict)]
                rows.extend(page)
                if len(page) < page_size:
                    break
                offset += len(page)

            frame = pd.DataFrame(rows)
            # Keep the known WPI fields, while tolerating provider schema additions.
            aliases = {
                "INDEX_NO": ["INDEX_NO", "index_no"],
                "PORT_NAME": ["PORT_NAME", "port_name", "NAME"],
                "COUNTRY": ["COUNTRY", "country"],
                "LATITUDE": ["LATITUDE", "latitude", "LAT"],
                "LONGITUDE": ["LONGITUDE", "longitude", "LON"],
                "HARBORSIZE": ["HARBORSIZE", "harborsize"],
                "HARBORTYPE": ["HARBORTYPE", "harbortype"],
            }
            normalized = {}
            for target, candidates in aliases.items():
                source = next((name for name in candidates if name in frame.columns), None)
                normalized[target] = frame[source] if source else None
            frame = pd.DataFrame(normalized)
            if frame.empty:
                last_error = "The port service responded, but returned no port records."
                continue
            frame["LATITUDE"] = pd.to_numeric(frame["LATITUDE"], errors="coerce")
            frame["LONGITUDE"] = pd.to_numeric(frame["LONGITUDE"], errors="coerce")
            frame["PORT_NAME"] = frame["PORT_NAME"].fillna("").astype(str).str.strip()
            frame["COUNTRY"] = frame["COUNTRY"].fillna("").astype(str).str.strip()
            frame = frame[
                frame["PORT_NAME"].ne("")
                & frame["LATITUDE"].between(-90, 90)
                & frame["LONGITUDE"].between(-180, 180)
            ].drop_duplicates(subset=["PORT_NAME", "COUNTRY", "LATITUDE", "LONGITUDE"])
            if frame.empty:
                last_error = "Port records were returned, but their names or coordinates were missing."
                continue
            frame["label"] = frame.apply(
                lambda row: f"{row['PORT_NAME']} · {row['COUNTRY']}", axis=1
            )
            frame.attrs["retrieved_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            frame.attrs["source_url"] = endpoint
            return frame.sort_values(["PORT_NAME", "COUNTRY"]).reset_index(drop=True)
        except (requests.RequestException, ValueError, TypeError, KeyError) as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            continue

    empty = pd.DataFrame(columns=[
        "INDEX_NO", "PORT_NAME", "COUNTRY", "LATITUDE", "LONGITUDE",
        "HARBORSIZE", "HARBORTYPE", "label"
    ])
    empty.attrs["error"] = f"Port directory unavailable from NGA and fallback source. Last response: {last_error}"
    return empty

@st.cache_data(ttl=120, show_spinner=False)
def get_live_vessels_near_port(latitude, longitude, radius_km=100):
    """Return recent AIS reports around one port; coverage depends on receivers."""
    try:
        lat = float(latitude)
        lon = float(longitude)
        radius = max(1, min(int(radius_km), 500))
    except (TypeError, ValueError):
        return {"vessels": [], "error": "A valid port location is required."}

    try:
        response = requests.get(
            f"{AIS_API}/ship/radius/{lat:.5f}/{lon:.5f}/{radius}",
            headers=HEADERS,
            timeout=TIMEOUT,
        )
        if response.status_code == 429:
            return {"vessels": [], "error": "The public AIS service is rate-limited. Wait briefly before refreshing."}
        response.raise_for_status()
        payload = response.json()
        if isinstance(payload, dict):
            rows = payload.get("ships") or payload.get("vessels") or payload.get("data") or []
        else:
            rows = payload if isinstance(payload, list) else []

        vessels = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            vessel_lat = row.get("latitude", row.get("lat"))
            vessel_lon = row.get("longitude", row.get("lon"))
            if vessel_lat is None or vessel_lon is None:
                continue
            try:
                vessel_lat, vessel_lon = float(vessel_lat), float(vessel_lon)
            except (TypeError, ValueError):
                continue
            if not (-90 <= vessel_lat <= 90 and -180 <= vessel_lon <= 180):
                continue
            vessels.append({
                "mmsi": row.get("mmsi"),
                "imo": row.get("imoNumber", row.get("imo")),
                "name": row.get("name") or "Unknown vessel",
                "vessel_type": row.get("vesselType") or "Unknown",
                "latitude": vessel_lat,
                "longitude": vessel_lon,
                "speed_knots": row.get("speedOverGround"),
                "course_deg": row.get("courseOverGround"),
                "heading_deg": row.get("heading"),
                "destination": row.get("destination") or "Not reported",
                "timestamp": row.get("timestamp"),
                "call_sign": row.get("callSign"),
                "navigational_status": row.get("navigationalStatus"),
            })
        return {
            "vessels": vessels,
            "retrieved_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "radius_km": radius,
            "error": None,
            "source_url": "https://api-docs.facha.dev/",
        }
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        return {"vessels": [], "error": f"The public AIS service returned HTTP {status}."}
    except (requests.RequestException, ValueError, TypeError):
        return {"vessels": [], "error": "Live vessel positions could not be retrieved right now."}


def great_circle_distance_km(lat1, lon1, lat2, lon2):
    """Return the great-circle distance between two coordinates in kilometres."""
    radius = 6371.0088
    p1, p2 = math.radians(float(lat1)), math.radians(float(lat2))
    dlat = math.radians(float(lat2) - float(lat1))
    dlon = math.radians(float(lon2) - float(lon1))
    value = math.sin(dlat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlon / 2) ** 2
    return radius * 2 * math.atan2(math.sqrt(value), math.sqrt(max(0.0, 1 - value)))


def great_circle_path(lat1, lon1, lat2, lon2, points=60):
    """Build a great-circle polyline as [longitude, latitude] pairs for maps."""
    lat1, lon1, lat2, lon2 = map(float, (lat1, lon1, lat2, lon2))
    phi1, lam1, phi2, lam2 = map(math.radians, (lat1, lon1, lat2, lon2))
    vector1 = (
        math.cos(phi1) * math.cos(lam1),
        math.cos(phi1) * math.sin(lam1),
        math.sin(phi1),
    )
    vector2 = (
        math.cos(phi2) * math.cos(lam2),
        math.cos(phi2) * math.sin(lam2),
        math.sin(phi2),
    )
    dot = max(-1.0, min(1.0, sum(a * b for a, b in zip(vector1, vector2))))
    omega = math.acos(dot)
    path = []
    for index in range(max(2, int(points))):
        fraction = index / (max(2, int(points)) - 1)
        if omega < 1e-9:
            vector = vector1
        else:
            scale1 = math.sin((1 - fraction) * omega) / math.sin(omega)
            scale2 = math.sin(fraction * omega) / math.sin(omega)
            vector = tuple(scale1 * a + scale2 * b for a, b in zip(vector1, vector2))
        x, y, z = vector
        latitude = math.degrees(math.atan2(z, math.sqrt(x * x + y * y)))
        longitude = math.degrees(math.atan2(y, x))
        path.append([longitude, latitude])
    return path
