"""AIO public data connectors. Empty results indicate provider failure, not synthetic replacement data."""
from datetime import datetime, timezone
import time
import requests
import pandas as pd
import streamlit as st

HEADERS = {"User-Agent": "ALL-IN-ONE-Global-Intelligence/0.1 public-data-app"}
TIMEOUT = 18
NEWS_TIMEOUT = 50
CITY_CATALOG = {
    "Bengaluru": (12.9716, 77.5946), "Delhi": (28.6139, 77.2090),
    "Mumbai": (19.0760, 72.8777), "Chennai": (13.0827, 80.2707),
    "Hyderabad": (17.3850, 78.4867), "Kolkata": (22.5726, 88.3639),
    "Pune": (18.5204, 73.8567), "Singapore": (1.3521, 103.8198),
    "London": (51.5072, -0.1276), "New York": (40.7128, -74.0060),
    "Tokyo": (35.6762, 139.6503), "São Paulo": (-23.5505, -46.6333),
}

def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def _json(url, params=None, timeout=TIMEOUT):
    response = requests.get(url, params=params, headers=HEADERS, timeout=timeout)
    response.raise_for_status()
    return response.json()

@st.cache_data(ttl=900, show_spinner=False)
def get_weather(city):
    if city not in CITY_CATALOG:
        return None
    lat, lon = CITY_CATALOG[city]
    try:
        data = _json("https://api.open-meteo.com/v1/forecast", {
            "latitude": lat, "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "forecast_days": 7, "timezone": "auto"
        })
        cur, daily = data.get("current", {}), data.get("daily", {})
        forecast = []
        for i, day in enumerate(daily.get("time", [])):
            forecast.append({
                "date": day,
                "temperature_max": (daily.get("temperature_2m_max") or [None]*99)[i],
                "temperature_min": (daily.get("temperature_2m_min") or [None]*99)[i],
                "rain_probability_max": (daily.get("precipitation_probability_max") or [None]*99)[i],
                "weather_code": (daily.get("weather_code") or [None]*99)[i],
            })
        return {
            "city": city, "latitude": lat, "longitude": lon,
            "temperature": cur.get("temperature_2m"), "feels_like": cur.get("apparent_temperature"),
            "humidity": cur.get("relative_humidity_2m"), "wind_speed": cur.get("wind_speed_10m"),
            "precipitation": cur.get("precipitation"), "weather_code": cur.get("weather_code"),
            "time": cur.get("time"), "timezone": data.get("timezone"),
            "retrieved_at": utc_now(), "daily": forecast,
            "source": "Open-Meteo", "source_url": "https://open-meteo.com/"
        }
    except (requests.RequestException, ValueError, TypeError, KeyError, IndexError):
        return None

@st.cache_data(ttl=120, show_spinner=False)
def get_earthquakes(period="day"):
    if period not in {"hour", "day", "week", "month"}:
        period = "day"
    url = f"https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_{period}.geojson"
    columns = ["event_id","time_utc","magnitude","place","longitude","latitude","depth_km","status","url","tsunami"]
    try:
        payload = _json(url)
        rows = []
        for f in payload.get("features", []):
            p = f.get("properties") or {}
            c = (f.get("geometry") or {}).get("coordinates") or [None, None, None]
            rows.append({
                "event_id": f.get("id"),
                "time_utc": datetime.fromtimestamp(p["time"]/1000, timezone.utc).isoformat() if p.get("time") else None,
                "magnitude": p.get("mag"), "place": p.get("place"),
                "longitude": c[0] if len(c)>0 else None, "latitude": c[1] if len(c)>1 else None,
                "depth_km": c[2] if len(c)>2 else None, "status": p.get("status"),
                "url": p.get("url"), "tsunami": p.get("tsunami")
            })
        df = pd.DataFrame(rows, columns=columns)
        df.attrs["retrieved_at"] = utc_now()
        df.attrs["source_generated"] = payload.get("metadata", {}).get("generated")
        return df
    except (requests.RequestException, ValueError, TypeError, KeyError):
        return pd.DataFrame(columns=columns)

@st.cache_data(ttl=600, show_spinner=False)
def get_news(query="world", limit=20, timespan="24h"):
    """Fetch headline metadata from Google News RSS; never fabricate missing results."""
    import xml.etree.ElementTree as ET

    windows = {"24h": "1d", "48h": "2d", "72h": "3d", "7d": "7d"}
    if timespan not in windows:
        timespan = "24h"
    params = {
        "q": f"{(query or 'world').strip()} when:{windows[timespan]}",
        "hl": "en-IN", "gl": "IN", "ceid": "IN:en"
    }
    try:
        response = requests.get(
            "https://news.google.com/rss/search", params=params,
            headers=HEADERS, timeout=NEWS_TIMEOUT
        )
        response.raise_for_status()
        root = ET.fromstring(response.content)
        rows = []
        for item in root.findall("./channel/item")[:min(max(int(limit), 1), 50)]:
            source = item.find("source")
            image_url = None
            # RSS publishers sometimes attach a thumbnail or media enclosure.
            # Only use image URLs explicitly supplied by the feed.
            for media_node in item.iter():
                if media_node.tag.split("}")[-1].lower() in {"thumbnail", "content", "enclosure"}:
                    candidate = media_node.attrib.get("url")
                    media_type = media_node.attrib.get("type", "")
                    if candidate and (media_type.startswith("image/") or "thumbnail" in media_node.tag.lower() or media_node.tag.split("}")[-1].lower() == "content"):
                        image_url = candidate
                        break
            rows.append({
                "title": item.findtext("title"),
                "url": item.findtext("link"),
                "domain": source.get("url", "") if source is not None else "",
                "publisher": source.text if source is not None else "Google News",
                "seendate": item.findtext("pubDate"),
                "image_url": image_url,
                "language": "en",
                "sourcecountry": "IN edition",
                "provider": "Google News RSS",
                "retrieved_at": utc_now(),
            })
        st.session_state["aio_news_diagnostic"] = (
            "" if rows else "Google News RSS returned no headlines for this search and time window."
        )
        return rows
    except requests.Timeout:
        st.session_state["aio_news_diagnostic"] = (
            f"Google News RSS did not respond within {NEWS_TIMEOUT} seconds. Retry later."
        )
        return []
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        st.session_state["aio_news_diagnostic"] = f"Google News RSS returned HTTP {status}."
        return []
    except (requests.RequestException, ET.ParseError, ValueError, TypeError) as exc:
        st.session_state["aio_news_diagnostic"] = (
            f"Google News RSS request failed: {type(exc).__name__}: {exc}"
        )
        return []

@st.cache_data(ttl=86400, show_spinner=False)
def get_world_bank_indicator(country, indicator, full=False):
    try:
        data = _json(f"https://api.worldbank.org/v2/country/{country}/indicator/{indicator}",
                     {"format":"json","per_page":100})
        if not isinstance(data, list) or len(data)<2 or not data[1]:
            return [] if full else None
        rows = []
        for r in data[1]:
            rows.append({
                "year": int(r["date"]) if r.get("date") else None,
                "value": float(r["value"]) if r.get("value") is not None else None,
                "country": (r.get("country") or {}).get("value"),
                "indicator": (r.get("indicator") or {}).get("value"),
                "retrieved_at": utc_now()
            })
        if full:
            return rows
        valid = [r for r in rows if r["value"] is not None]
        return max(valid, key=lambda x:x["year"]) if valid else None
    except (requests.RequestException, ValueError, TypeError, KeyError):
        return [] if full else None

@st.cache_data(ttl=1800, show_spinner=False)
def get_air_quality(city):
    if city not in CITY_CATALOG:
        return None
    lat, lon = CITY_CATALOG[city]
    try:
        data = _json("https://air-quality-api.open-meteo.com/v1/air-quality", {
            "latitude":lat, "longitude":lon, "current":"european_aqi,pm10,pm2_5", "timezone":"auto"
        })
        cur = data.get("current", {})
        return {"european_aqi":cur.get("european_aqi"),"pm10":cur.get("pm10"),
                "pm2_5":cur.get("pm2_5"),"time":cur.get("time"),"retrieved_at":utc_now()}
    except (requests.RequestException, ValueError, TypeError, KeyError):
        return None


@st.cache_data(ttl=300, show_spinner=False)
def get_disaster_alerts(days=30):
    """Fetch recent global multi-hazard alerts from the public GDACS GeoJSON API."""
    try:
        days = min(max(int(days), 1), 90)
    except (TypeError, ValueError):
        days = 30
    now = datetime.now(timezone.utc)
    start_date = (now - pd.Timedelta(days=days)).date().isoformat()
    end_date = now.date().isoformat()
    url = "https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH"
    try:
        payload = _json(url, {
            "eventlist": "EQ;TC;FL;VO;DR;WF",
            "fromdate": start_date,
            "todate": end_date,
            "alertlevel": "green;orange;red",
        })
        features = payload.get("features", []) if isinstance(payload, dict) else []
        rows = []
        for feature in features:
            if not isinstance(feature, dict):
                continue
            props = feature.get("properties") or {}
            if not isinstance(props, dict):
                continue
            normalized = {str(key).lower(): value for key, value in props.items()}
            geometry = feature.get("geometry") or {}
            coordinates = geometry.get("coordinates") if isinstance(geometry, dict) else None
            latitude = normalized.get("latitude", normalized.get("lat"))
            longitude = normalized.get("longitude", normalized.get("lon", normalized.get("long")))
            try:
                if latitude is not None and longitude is not None:
                    latitude, longitude = float(latitude), float(longitude)
                elif geometry.get("type") == "Point" and coordinates and len(coordinates) >= 2:
                    longitude, latitude = float(coordinates[0]), float(coordinates[1])
                elif geometry.get("type") == "Polygon" and coordinates and coordinates[0]:
                    ring = coordinates[0]
                    longitude = sum(float(point[0]) for point in ring) / len(ring)
                    latitude = sum(float(point[1]) for point in ring) / len(ring)
                else:
                    latitude, longitude = None, None
            except (TypeError, ValueError, IndexError):
                latitude, longitude = None, None

            event_type = normalized.get("eventtype", normalized.get("event_type", ""))
            event_id = normalized.get("eventid", normalized.get("event_id", feature.get("id", "")))
            event_name = (
                normalized.get("name") or normalized.get("eventname")
                or normalized.get("event_name") or normalized.get("htmldescription")
                or "Unnamed hazard event"
            )
            alert_level = str(normalized.get("alertlevel", normalized.get("alert_level", "unknown"))).lower()
            report_url = normalized.get("url") or normalized.get("eventurl") or ""
            if not str(report_url).startswith("http"):
                report_url = (
                    f"https://www.gdacs.org/report.aspx?eventtype={event_type}&eventid={event_id}"
                    if event_type and event_id else "https://www.gdacs.org/"
                )
            rows.append({
                "event_id": str(event_id),
                "event_type": str(event_type).upper(),
                "event_name": str(event_name),
                "alert_level": alert_level.title(),
                "country": normalized.get("country") or normalized.get("countryname") or "Not specified",
                "from_date": normalized.get("fromdate") or normalized.get("from_date"),
                "to_date": normalized.get("todate") or normalized.get("to_date"),
                "latitude": latitude,
                "longitude": longitude,
                "url": report_url,
                "source": "GDACS",
                "retrieved_at": utc_now(),
            })
        return pd.DataFrame(rows, columns=[
            "event_id", "event_type", "event_name", "alert_level", "country",
            "from_date", "to_date", "latitude", "longitude", "url", "source", "retrieved_at",
        ])
    except (requests.RequestException, ValueError, TypeError, KeyError):
        return pd.DataFrame(columns=[
            "event_id", "event_type", "event_name", "alert_level", "country",
            "from_date", "to_date", "latitude", "longitude", "url", "source", "retrieved_at",
        ])


@st.cache_data(ttl=3600, show_spinner=False)
def geocode_place(place):
    """Resolve a place name with OpenStreetMap Nominatim."""
    place = str(place or "").strip()
    if len(place) < 2:
        return None
    try:
        results = _json(
            "https://nominatim.openstreetmap.org/search",
            {"q": place, "format": "jsonv2", "limit": 1},
            timeout=TIMEOUT,
        )
        if not results:
            return None
        item = results[0]
        return {
            "name": item.get("name") or place,
            "display_name": item.get("display_name") or place,
            "latitude": float(item["lat"]),
            "longitude": float(item["lon"]),
            "osm_type": item.get("osm_type"),
            "osm_id": item.get("osm_id"),
        }
    except (requests.RequestException, ValueError, TypeError, KeyError, IndexError):
        return None


@st.cache_data(ttl=300, show_spinner=False)
@st.cache_data(ttl=300, show_spinner=False)
def get_road_route(origin, destination, travel_mode="car"):
    """Get a route estimate using public OSM car, bicycle or foot routing profiles."""
    profiles = {
        "car": ("https://routing.openstreetmap.de/routed-car/route/v1/driving", "Car"),
        "motorcycle": ("https://routing.openstreetmap.de/routed-car/route/v1/driving", "Motorcycle (car-road approximation)"),
        "bicycle": ("https://routing.openstreetmap.de/routed-bike/route/v1/driving", "Bicycle"),
        "walking": ("https://routing.openstreetmap.de/routed-foot/route/v1/driving", "Walking"),
    }
    if travel_mode not in profiles:
        return None
    route_base, mode_label = profiles[travel_mode]
    start = geocode_place(origin)
    time.sleep(1.05)  # Respect Nominatim's public-service one-request-per-second limit.
    finish = geocode_place(destination)
    if not start or not finish:
        return None
    try:
        coordinates = (
            f"{start['longitude']},{start['latitude']};"
            f"{finish['longitude']},{finish['latitude']}"
        )
        payload = _json(
            f"{route_base}/{coordinates}",
            {"overview": "full", "geometries": "geojson", "steps": "false"},
            timeout=TIMEOUT,
        )
        routes = payload.get("routes", []) if isinstance(payload, dict) else []
        if not routes:
            return None
        route = routes[0]
        geometry = route.get("geometry") or {}
        path = geometry.get("coordinates") or []
        if len(path) < 2:
            return None
        return {
            "origin": start,
            "destination": finish,
            "distance_km": float(route.get("distance", 0)) / 1000,
            "duration_minutes": float(route.get("duration", 0)) / 60,
            "coordinates": path,
            "travel_mode": travel_mode,
            "mode_label": mode_label,
            "provider": f"OpenStreetMap routing profile ({travel_mode})",
            "retrieved_at": utc_now(),
        }
    except (requests.RequestException, ValueError, TypeError, KeyError):
        return None


@st.cache_data(ttl=1800, show_spinner=False)
def get_nearby_rail_stations(place, radius_m=12000):
    """Find mapped railway stations and halts near a geocoded place using OSM Overpass."""
    location = geocode_place(place)
    columns = ["name", "railway", "operator", "latitude", "longitude", "osm_type", "osm_id", "map_url"]
    if not location:
        return pd.DataFrame(columns=columns)
    radius_m = min(max(int(radius_m), 1000), 50000)
    query = (
        '[out:json][timeout:20];('
        f'node["railway"~"^(station|halt)$"](around:{radius_m},{location["latitude"]},{location["longitude"]});'
        f'way["railway"~"^(station|halt)$"](around:{radius_m},{location["latitude"]},{location["longitude"]});'
        f'relation["railway"~"^(station|halt)$"](around:{radius_m},{location["latitude"]},{location["longitude"]});'
        ');out center tags;'
    )
    try:
        payload = _json(
            "https://overpass-api.de/api/interpreter",
            {"data": query},
            timeout=25,
        )
        rows = []
        for element in (payload or {}).get("elements", []):
            tags = element.get("tags") or {}
            center = element.get("center") or {}
            lat = element.get("lat", center.get("lat"))
            lon = element.get("lon", center.get("lon"))
            if lat is None or lon is None:
                continue
            rows.append({
                "name": tags.get("name") or tags.get("name:en") or "Unnamed railway stop",
                "railway": tags.get("railway", "station"),
                "operator": tags.get("operator") or "Not listed",
                "latitude": float(lat),
                "longitude": float(lon),
                "osm_type": element.get("type", ""),
                "osm_id": element.get("id", ""),
                "map_url": f"https://www.openstreetmap.org/{element.get('type','node')}/{element.get('id','')}",
            })
        frame = pd.DataFrame(rows, columns=columns)
        if not frame.empty:
            frame = frame.drop_duplicates(subset=["osm_type", "osm_id"])
            frame = frame.sort_values("name").reset_index(drop=True)
        return frame
    except (requests.RequestException, ValueError, TypeError, KeyError):
        return pd.DataFrame(columns=columns)


SPORTS = {
    "Cricket": "cricket",
    "Football": "football",
    "Basketball": "basketball",
    "Tennis": "tennis",
}

@st.cache_data(ttl=60, show_spinner=False)
def get_sports_matches(sport="cricket", limit=30):
    """Fetch recent/live/upcoming match cards from SportScore public API."""
    sport = sport if sport in SPORTS.values() else "cricket"
    limit = min(max(int(limit), 1), 50)
    try:
        payload = _json(
            "https://sportscore.com/api/widget/matches/",
            {"sport": sport, "limit": limit, "src": "all-in-one"},
            timeout=TIMEOUT,
        )
        matches = payload.get("matches", []) if isinstance(payload, dict) else []
        rows = []
        for match in matches:
            relative_url = match.get("url") or ""
            if relative_url.startswith("/"):
                match_url = "https://sportscore.com" + relative_url
            elif relative_url.startswith("https://sportscore.com/"):
                match_url = relative_url
            else:
                match_url = "https://sportscore.com/"
            rows.append({
                "sport": sport,
                "home": match.get("home") or "Home",
                "away": match.get("away") or "Away",
                "home_score": match.get("home_score") or "—",
                "away_score": match.get("away_score") or "—",
                "status": match.get("status") or "unknown",
                "status_text": match.get("status_text") or "Status unavailable",
                "time": match.get("time"),
                "competition": match.get("competition") or "Competition unavailable",
                "home_logo": match.get("home_logo"),
                "away_logo": match.get("away_logo"),
                "competition_logo": match.get("competition_logo"),
                "country": match.get("country"),
                "url": match_url,
                "provider_updated_at": payload.get("updated"),
                "retrieved_at": utc_now(),
                "provider": "SportScore",
            })
        return rows
    except (requests.RequestException, ValueError, TypeError, KeyError):
        return []


def _railradar_api_key():
    """Read the RailRadar key only from Streamlit secrets; never from source files."""
    try:
        return str(st.secrets.get("RAILRADAR_API_KEY", "")).strip()
    except Exception:
        return ""


def _railradar_request(path, params=None, api_key=None):
    key = str(api_key or _railradar_api_key()).strip()
    if not key:
        return {"data": None, "error": "RailRadar API key is missing. Add RAILRADAR_API_KEY to Streamlit Cloud → App settings → Secrets."}
    try:
        response = requests.get(
            f"https://api.railradar.in{path}",
            params=params,
            headers={**HEADERS, "Authorization": f"Bearer {key}", "Accept": "application/json"},
            timeout=TIMEOUT,
        )
        response.raise_for_status()
        payload = response.json()
        return {
            "data": payload.get("data") if isinstance(payload, dict) else None,
            "meta": payload.get("meta") if isinstance(payload, dict) else {},
            "error": None,
            "quota_remaining_month": response.headers.get("X-RateLimit-Remaining-Month"),
            "quota_remaining_minute": response.headers.get("X-RateLimit-Remaining-Min"),
        }
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else None
        try:
            detail = exc.response.json().get("message") or exc.response.json().get("error")
        except (ValueError, AttributeError):
            detail = None
        messages = {
            401: "RailRadar rejected the API key. Check RAILRADAR_API_KEY in Streamlit Secrets.",
            403: "RailRadar denied this endpoint for the current API plan.",
            404: "RailRadar could not find the requested station or train.",
            429: "RailRadar rate limit reached. Wait before searching again.",
        }
        return {"data": None, "error": messages.get(status, f"RailRadar API error ({status}): {detail or 'request failed'}")}
    except (requests.RequestException, ValueError, TypeError) as exc:
        return {"data": None, "error": f"RailRadar is temporarily unavailable: {exc.__class__.__name__}"}


@st.cache_data(ttl=86400, show_spinner=False)
def _get_railradar_station_directory_cached(api_key):
    result = _railradar_request("/v1/lookup/stations", {"lang": "en"}, api_key=api_key)
    if result.get("error"):
        return {"stations": [], "error": result["error"]}
    payload = result.get("data")
    stations = []
    if isinstance(payload, dict):
        stations = [{"code": str(code).upper(), "name": str(name)} for code, name in payload.items()]
    elif isinstance(payload, list):
        stations = [{
            "code": str(item.get("code", "")).upper(),
            "name": str(item.get("name") or item.get("code") or ""),
        } for item in payload if isinstance(item, dict)]
    stations = [item for item in stations if item["code"] and item["name"]]
    stations.sort(key=lambda item: item["name"].casefold())
    return {"stations": stations, "error": None}


def get_railradar_station_directory():
    """Use a key-aware daily cache; missing secrets are never cached."""
    key = _railradar_api_key()
    if not key:
        return {"stations": [], "error": "RailRadar API key is missing. Add RAILRADAR_API_KEY to Streamlit Cloud → App settings → Secrets."}
    return _get_railradar_station_directory_cached(key)


@st.cache_data(ttl=60, show_spinner=False)
def get_railradar_trains_between(from_code, to_code, journey_date, category=None, by_city=False, live=True):
    """Search trains between station codes with provider live status enrichment."""
    params = {"date": journey_date, "byCity": str(bool(by_city)).lower(), "live": str(bool(live)).lower(), "lang": "en"}
    if category:
        params["category"] = category
    result = _railradar_request(
        f"/v1/trains/between/{str(from_code).upper()}/{str(to_code).upper()}",
        params,
    )
    if result.get("error"):
        return result
    return {"data": result.get("data") or {}, "meta": result.get("meta") or {}, "error": None}


@st.cache_data(ttl=30, show_spinner=False)
def get_railradar_live_train(train_number, journey_date):
    """Fetch a selected train's live running status and station-by-station route."""
    result = _railradar_request(
        f"/v1/trains/{str(train_number).strip()}/live",
        {"date": journey_date, "geometry": "true", "includeCoordinates": "true", "lang": "en"},
    )
    if result.get("error"):
        return result
    return {"data": result.get("data") or {}, "meta": result.get("meta") or {}, "error": None}


def source_registry():
    return [
        ["Open-Meteo Forecast","Weather","Forecast/current model conditions","15 min","Connected"],
        ["Open-Meteo Air Quality","Environment","Air-quality model output","30 min","Connected"],
        ["USGS ComCat","Geoscience","Recent earthquake GeoJSON events","2 min","Connected"],
        ["GDACS","Disaster risk","Global earthquake, cyclone, flood, volcano, drought and wildfire alerts","5 min cache","Connected · provider classifications"],
        ["Google News RSS","News","Searchable headline metadata and publisher links","10 min","Connected"],
        ["SportScore","Sports","Cricket, football, basketball and tennis match scores and fixtures","60 sec provider cache","Connected"],
        ["GDELT DOC API","News","Indexed article metadata and source links","Provider-limited","Rate-limited / not used by search"],
        ["World Bank Indicators","Economy","Annual historical indicators","24 hours","Connected"],
        ["CARTO basemap","Maps","Basemap style","Provider-managed","Configured"],
        ["OpenSky Network","Aviation","Regional live aircraft positions; experimental tracks; previous-day airport activity","60 sec live-state cache; 6 hour airport-history cache; anonymous quota applies","Connected with coverage limits"],
        ["OAG Flight Info API","Aviation","Airport-pair scheduled flight search and provider status fields","On demand; free-tier quota applies","Optional · API key required"],
        ["OAG Connections API","Aviation","Weekly refreshed connecting-flight records","On demand; free-tier quota applies","Optional · API key required"],
        ["OAG Master Data API","Aviation","Airport, airline and aircraft reference lookups","On demand; free-tier quota applies","Optional · API key and endpoint entitlement required"],
        ["Maritime/AIS providers","Shipping","Vessel positions and port events","Not connected","Planned"],
        ["Authorized webcam publishers","Public media","Public embeddable streams","Not connected","Planned"],
        ["AIO Local SQLite","Data Platform","Append-only local snapshots and ingestion history","On demand","Connected"],
        ["OurAirports","Transport","Major and medium airports with scheduled-service reference data","Daily cache","Connected reference data"],
        ["OpenStreetMap Nominatim","Geocoding","Place-name lookup for road routes and rail station searches","1 hour cache","Connected · public-use policy applies"],
        ["OSRM demo routing","Road transport","Driving route geometry, distance and base duration estimate","5 min cache","Connected · no live traffic; demo service limits apply"],
        ["OpenStreetMap Overpass","Rail transport","Mapped railway stations and halts near a searched place","30 min cache","Connected · reference data only"],
        ["RailRadar API","Rail transport","Station directory, trains between stations and live train tracking","24 hour station cache; 60 sec search cache","Optional · API key required"],
    ]

@st.cache_data(ttl=86400, show_spinner=False)
def get_airports():
    """Fetch the public-domain OurAirports reference dataset.

    This is infrastructure reference data, not a live flight or operational-status feed.
    """
    columns = [
        "ident", "type", "name", "latitude_deg", "longitude_deg",
        "iso_country", "municipality", "scheduled_service", "iata_code", "icao_code",
    ]
    try:
        url = "https://davidmegginson.github.io/ourairports-data/airports.csv"
        response = requests.get(url, headers=HEADERS, timeout=45)
        response.raise_for_status()
        from io import BytesIO
        frame = pd.read_csv(BytesIO(response.content), usecols=lambda col: col in columns, low_memory=False)
        for column in columns:
            if column not in frame.columns:
                frame[column] = None
        frame = frame[columns].copy()
        frame["latitude_deg"] = pd.to_numeric(frame["latitude_deg"], errors="coerce")
        frame["longitude_deg"] = pd.to_numeric(frame["longitude_deg"], errors="coerce")
        frame = frame[
            frame["type"].isin(["large_airport", "medium_airport"])
            & (frame["scheduled_service"].astype(str).str.lower() == "yes")
            & frame["latitude_deg"].between(-90, 90)
            & frame["longitude_deg"].between(-180, 180)
        ].dropna(subset=["latitude_deg", "longitude_deg"])
        frame.attrs["retrieved_at"] = utc_now()
        frame.attrs["source_url"] = url
        return frame.reset_index(drop=True)
    except (requests.RequestException, ValueError, TypeError, pd.errors.ParserError):
        return pd.DataFrame(columns=columns)

