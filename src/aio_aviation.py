"""OpenSky-based live aircraft position and track connector.

This connector shows aircraft transmitting position data within a selected region.
It does not provide commercial airline schedules or reliable live airport arrival/departure boards.
"""
from datetime import datetime, timezone, timedelta
import requests
import pandas as pd
import streamlit as st

API = "https://opensky-network.org/api"
HEADERS = {"User-Agent": "ALL-IN-ONE-Global-Intelligence/0.3 public-flight-tracker"}
TIMEOUT = 20

REGIONS = {
    "India": (5.0, 35.0, 67.0, 98.0),
    "Europe": (34.0, 72.0, -12.0, 35.0),
    "North America": (8.0, 72.0, -170.0, -50.0),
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
            if len(state) < 11 or state[5] is None or state[6] is None or state[8] is True:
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
                "on_ground": state[8],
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
def get_live_aircraft_track(icao24, track_time=0):
    """Retrieve an OpenSky aircraft trajectory; the endpoint is experimental.

    Use track_time=0 for a currently active flight, or a Unix timestamp inside
    a known historical flight to request that flight's trajectory.
    """
    if not icao24:
        return []
    try:
        response = requests.get(
            f"{API}/tracks/all",
            params={"icao24": str(icao24).lower(), "time": int(track_time or 0)},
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


@st.cache_data(ttl=21600, show_spinner=False)
def get_airport_activity(airport_icao, direction="arrival"):
    """Return OpenSky airport arrivals/departures for the previous complete UTC day.

    OpenSky updates these airport endpoints in a nightly batch. The result is
    historical activity, not a live airport board or operational flight status.
    """
    airport = str(airport_icao or "").strip().upper()
    direction = str(direction or "arrival").strip().lower()
    if len(airport) != 4 or not airport.isalnum():
        return {"error": "Enter a valid four-character ICAO airport code, such as VOBL.", "flights": []}
    if direction not in {"arrival", "departure"}:
        direction = "arrival"

    today_utc = datetime.now(timezone.utc).date()
    previous_day = today_utc - timedelta(days=1)
    begin_dt = datetime(previous_day.year, previous_day.month, previous_day.day, tzinfo=timezone.utc)
    end_dt = begin_dt + timedelta(days=1)
    begin = int(begin_dt.timestamp())
    end = int(end_dt.timestamp())

    try:
        response = requests.get(
            f"{API}/flights/{direction}",
            params={"airport": airport, "begin": begin, "end": end},
            headers=HEADERS,
            timeout=TIMEOUT,
        )
        if response.status_code == 404:
            rows = []
        else:
            response.raise_for_status()
            payload = response.json()
            rows = payload if isinstance(payload, list) else []
        flights = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            first_seen = row.get("firstSeen")
            last_seen = row.get("lastSeen")
            flights.append({
                "callsign": str(row.get("callsign") or "").strip() or "Unknown",
                "icao24": row.get("icao24"),
                "departure_airport": row.get("estDepartureAirport"),
                "arrival_airport": row.get("estArrivalAirport"),
                "first_seen_epoch": first_seen,
                "last_seen_epoch": last_seen,
                "first_seen_utc": _utc(first_seen),
                "last_seen_utc": _utc(last_seen),
            })
        return {
            "airport_icao": airport,
            "direction": direction,
            "flights": flights,
            "window_start_utc": begin_dt.strftime("%Y-%m-%d %H:%M UTC"),
            "window_end_utc": end_dt.strftime("%Y-%m-%d %H:%M UTC"),
            "retrieved_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "error": None,
        }
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        return {"error": f"OpenSky returned HTTP {status}. The request may be rate-limited or unavailable.", "flights": []}
    except (requests.RequestException, ValueError, TypeError):
        return {"error": "OpenSky airport activity could not be retrieved. Try again later.", "flights": []}


@st.cache_data(ttl=900, show_spinner=False)
def search_route_flights(origin, destination, travel_date):
    """Search OAG Flight Info v2 for scheduled flights and available status."""
    origin = str(origin or "").strip().upper()
    destination = str(destination or "").strip().upper()
    if len(origin) != 3 or len(destination) != 3 or origin == destination:
        return {"error": "Choose two different airports from the list.", "flights": []}
    api_key = _oag_key("flight_info")
    if not api_key:
        return {"error": "OAG Flight Info key is missing. Add OAG_FLIGHT_INFO_SUBSCRIPTION_KEY to Streamlit Secrets.", "flights": [], "setup_url": "https://developers.oag.com/"}
    params = {
        "DepartureDateTime": travel_date.strftime("%Y-%m-%d"),
        "DepartureAirport": origin, "ArrivalAirport": destination,
        "CodeType": "IATA", "version": "v2", "Limit": 10, "Content": "Status",
    }
    try:
        response = requests.get(
            "https://api.oag.com/flight-instances/", params=params,
            headers={"Subscription-Key": api_key, "Accept": "application/json"},
            timeout=25,
        )
        response.raise_for_status()
        payload = response.json()
        data = payload.get("data", payload) if isinstance(payload, dict) else payload
        if isinstance(data, dict):
            data = data.get("flightInstances", data.get("flights", data.get("items", [])))
        rows = data if isinstance(data, list) else []
        return {
            "flights": rows[:10], "paging": payload.get("paging", {}) if isinstance(payload, dict) else {},
            "retrieved_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "provider": "OAG Flight Info API v2",
            "error": None if rows else "No scheduled flights were returned for this airport pair and date."
        }
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        if status in (401, 403):
            message = f"OAG rejected the Flight Info key (HTTP {status}). Check that the Flight Info product is subscribed and its key is saved as OAG_FLIGHT_INFO_SUBSCRIPTION_KEY."
        elif status == 429:
            message = "OAG Flight Info request limit reached (HTTP 429). Wait for the quota window to reset."
        else:
            message = f"OAG Flight Info returned HTTP {status}. Check the route, date and product subscription."
        return {"error": message, "flights": []}
    except (requests.RequestException, ValueError, TypeError) as exc:
        return {"error": f"Flight search could not be completed ({type(exc).__name__}).", "flights": []}



def _oag_key(product):
    """Read a product-specific OAG key, supporting common secret-name variants."""
    aliases = {
        "flight_info": ("OAG_FLIGHT_INFO_SUBSCRIPTION_KEY", "OAG_FLIGHT_INFO_API_KEY", "OAG_FLIGHT_INFO_KEY", "OAG_SUBSCRIPTION_KEY"),
        "connections": ("OAG_CONNECTIONS_SUBSCRIPTION_KEY", "OAG_FLIGHT_INFO_CONNECTIONS_SUBSCRIPTION_KEY", "OAG_CONNECTIONS_API_KEY", "OAG_FLIGHT_INFO_CONNECTIONS_API_KEY", "OAG_CONNECTIONS_KEY"),
        "master_data": ("OAG_MASTER_DATA_SUBSCRIPTION_KEY", "OAG_MASTER_DATA_API_KEY", "OAG_MASTER_DATA_KEY"),
    }
    for name in aliases.get(product, (product,)):
        try:
            value = str(st.secrets.get(name, "") or "").strip()
        except Exception:
            value = ""
        if value:
            return value
    return ""



def _oag_get(path, params, secret_name):
    key = _oag_key({"OAG_CONNECTIONS_SUBSCRIPTION_KEY": "connections", "OAG_MASTER_DATA_SUBSCRIPTION_KEY": "master_data"}.get(secret_name, secret_name))
    if not key:
        return {"error": f"Missing {secret_name} in Streamlit Secrets.", "data": []}
    try:
        response = requests.get(
            f"https://api.oag.com/{path.lstrip('/')}",
            params=params,
            headers={"Subscription-Key": key, "Ocp-Apim-Subscription-Key": key, "Accept": "application/json"},
            timeout=25,
        )
        response.raise_for_status()
        payload = response.json()
        data = payload.get("data", payload) if isinstance(payload, dict) else payload
        if isinstance(data, dict):
            for candidate in ("connections", "locations", "carriers", "equipment", "items", "results"):
                if isinstance(data.get(candidate), list):
                    data = data[candidate]
                    break
            else:
                data = [data]
        return {"data": data if isinstance(data, list) else [], "paging": payload.get("paging", {}) if isinstance(payload, dict) else {}, "retrieved_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"), "error": None}
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        return {"error": f"OAG returned HTTP {status}. Verify product subscription, key and query parameters.", "data": []}
    except (requests.RequestException, ValueError, TypeError) as exc:
        return {"error": f"OAG request failed ({type(exc).__name__}).", "data": []}

@st.cache_data(ttl=3600, show_spinner=False)
def search_connections(origin, destination, travel_date):
    """Search OAG's weekly refreshed single-connection dataset."""
    origin = str(origin or "").strip().upper()
    destination = str(destination or "").strip().upper()
    if len(origin) != 3 or len(destination) != 3 or origin == destination:
        return {"error": "Enter different three-letter IATA airport codes.", "data": []}
    return _oag_get("connections", {"DepartureAirport": origin, "ArrivalAirport": destination, "DepartureDate": travel_date.strftime("%Y-%m-%d"), "ToDate": travel_date.strftime("%Y-%m-%d"), "Limit": 10}, "OAG_CONNECTIONS_SUBSCRIPTION_KEY")

@st.cache_data(ttl=86400, show_spinner=False)
def search_master_data(kind, term, code_type="IATA"):
    """Look up OAG master reference records; one record per free-tier call."""
    paths = {
        "Airports": ("locations", "AirportCode", {"IATA", "ICAO", "FAA"}),
        "Airlines": ("carriers", "CarrierCode", {"IATA", "ICAO"}),
        "Aircraft": ("equipment", "AircraftCode", {"IATA", "ICAO", "FAA"}),
    }
    if kind not in paths:
        return {"error": "Choose Airports, Airlines or Aircraft.", "data": []}
    path, parameter, supported_code_types = paths[kind]
    selected_code_type = str(code_type or "IATA").upper()
    if selected_code_type not in supported_code_types:
        selected_code_type = "IATA"
    params = {"Limit": 1, "CodeType": selected_code_type}
    if term:
        params[parameter] = str(term).strip().upper()
    return _oag_get(path, params, "OAG_MASTER_DATA_SUBSCRIPTION_KEY")
