"""OpenSky-based live aircraft position and track connector.

This connector shows aircraft transmitting position data within a selected region.
It does not provide commercial airline schedules or reliable live airport arrival/departure boards.
"""
from datetime import datetime, timezone
import requests
import pandas as pd
import streamlit as st

API = "https://opensky-network.org/api"
HEADERS = {"User-Agent": "ALL-IN-ONE-Global-Intelligence/0.3 public-flight-tracker"}
TIMEOUT = 20

REGIONS = {
    "India": (5.0, 35.0, 67.0, 98.0),
    "Europe": (34.0, 72.0, -12.0, 35.0),
    "North America": (8.0,  ie:=72.0, -170.0, -50.0),
    "East Asia": (5.0, 55.0, 95.0, 155.0),
}

def _utc(ts):
    if ts is None:
        return None
    try:
        return datetime.fromtimestamp(int(ts), timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    except (TypeError, ValueError, OSError):
        return None

@st.cache_data(ttl=60, show_spinner=False)
def get_live_aircraft(region="India"):
    """Fetch current OpenSky state vectors for a bounded region (anonymous access)."""
    if region not in REGIONS:
        region = "India"
    lamin, lamax, lomin, lomax = REGIONS[region]
    try:
        response = requests.get(
            f"{API}/states/all",
            params={"lamin": lamin, "lamax": lamax, "lomin": lomin, "lomax": lomax},
            headers=HEADERS, timeout=TIMEOUT,
        )
        response.raise_for_status()
        payload = response.json() or {}
        rows = []
        for state in payload.get("states") or []:
            if len(state) < 11 or state[5] is None or state[6] is None:
                continue
            rows.append({
                "icao24": state[0],
                "callsign": (state[1] or "").strip() or "Unknown callsign",
                "origin_country": state[2],
                "time_position": state[3],
                "last_contact": state[4],
                "longitude": state[5],
                "latitude": state[6],
                "baro_altitude_m": state[7],
                "on_ground": bool(state[8]),
                "velocity_ms": state[9],
                "heading_deg": state[10],
                "vertical_rate_ms": state[11] if len(state) > 11 else None,
                "geo_altitude_m": state[13] if len(state) > 13 else None,
                "squawk": state[14] if len(state) > 14 else None,
                "last_contact_utc": _utc(state[4]),
            })
        frame = pd.DataFrame(rows)
        if not frame.empty:
            frame = frame.sort_values(["callsign", "last_contact"], ascending=[True, False])
        frame.attrs["retrieved_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        frame.attrs["provider_time"] = _utc(payload.get("time"))
        frame.attrs["source_url"] = "https://openskynetwork.github.io/opensky-api/rest.html"
        return frame.reset_index(drop=True)
    except (requests.RequestException, ValueError, TypeError):
        empty = pd.DataFrame()
        empty.attrs["error"] = "OpenSky did not return aircraft positions. The service may be unavailable or rate-limited."
        return empty

@st.cache_data(ttl=60, show_spinner=False)
def get_live_aircraft_track(icao24):
    """Retrieve the current trajectory for one aircraft; endpoint is experimental."""
    if not icao24:
        return []
    try:
        response = requests.get(
            f"{API}/tracks/all",
            params={"icao24": str(icao24).lower(), "time": 0},
            headers=HEADERS, timeout=TIMEOUT,
        )
        if response.status_code == 404:
            return []
        response.raise_for_status()
        payload = response.json() or {}
        points = []
        for item in payload.get("path") or []:
            if len(item) >= 3 and item[1] is not None and item[2] is not None:
                points.append({
                    "time_utc": _utc(item[0]),
                    "latitude": item[1],
                    "longitude": item[2],
                    "altitude_m": item[3] if len(item) > 3 else None,
                    "heading_deg": item[4] if len(item) > 4 else None,
                    "on_ground": item[5] if len(item) > 5 else None,
                })
        return points
    except (requests.RequestException, ValueError, TypeError):
        return []
