import streamlit as st
import pandas as pd
import pydeck as pdk
from datetime import datetime, timezone
from src.aio_services import CITY_CATALOG, get_weather, get_earthquakes, get_news, get_world_bank_indicator, get_air_quality, source_registry, SPORTS, get_sports_matches, get_airports, get_disaster_alerts, get_road_route, get_nearby_rail_stations, get_railradar_station_directory, get_railradar_trains_between, get_railradar_live_train
from src.aio_aviation import REGIONS, get_live_aircraft, get_live_aircraft_track, get_airport_activity, search_route_flights, search_connections, search_master_data
from src import aio_storage
from src.aio_maritime import get_world_ports, get_live_vessels_near_port, great_circle_distance_km, great_circle_path

st.set_page_config(page_title="ALL IN ONE | Global Intelligence", page_icon="🌐", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');
:root{--bg:#080e18;--panel:#101b2a;--line:rgba(151,177,205,.16);--green:#66e6b2;--muted:#95a8bd}
html,body,[class*="css"]{font-family:'Manrope',sans-serif}
.stApp{background:radial-gradient(ellipse at 80% 0%,rgba(41,135,112,.15),transparent 33%),#080e18;color:#edf5fb}
[data-testid="stSidebar"]{background:#0b1421;border-right:1px solid var(--line)}
.block-container{padding-top:1.7rem;max-width:1500px}
.aio-brand{font-size:1.05rem;font-weight:800;letter-spacing:.16em;color:#f0f7fb}.aio-brand span{color:var(--green)}
.kicker{color:var(--green);font:500 .68rem 'DM Mono',monospace;letter-spacing:.18em;text-transform:uppercase}
.hero{font-size:clamp(2rem,4vw,3.4rem);font-weight:800;letter-spacing:-.055em;line-height:1.05;margin:.3rem 0 .55rem}
.sub{color:#9eb0c3;max-width:850px;font-size:.98rem}
.card{background:linear-gradient(145deg,rgba(18,32,49,.96),rgba(12,22,36,.96));border:1px solid var(--line);border-radius:17px;padding:17px 18px;min-height:106px}
.label{color:#91a5ba;font:500 .66rem 'DM Mono',monospace;letter-spacing:.1em;text-transform:uppercase}
.value{font-size:1.8rem;font-weight:800;letter-spacing:-.04em;margin:.25rem 0;color:#f3f8fc}
.note{color:#8da3b8;font-size:.74rem}
.chip{display:inline-block;border:1px solid rgba(102,230,178,.24);color:#74e9b9;background:rgba(102,230,178,.07);padding:4px 9px;border-radius:99px;font:500 .65rem 'DM Mono',monospace}
.section{font-size:1.12rem;font-weight:750;letter-spacing:-.025em;margin:.6rem 0 .15rem}
.stButton>button,.stDownloadButton>button{border-radius:10px;border:1px solid rgba(102,230,178,.35);background:rgba(102,230,178,.09);color:#dff9ed}
div[data-testid="stMetric"]{background:linear-gradient(145deg,rgba(18,32,49,.96),rgba(12,22,36,.96));border:1px solid var(--line);padding:15px 16px;border-radius:15px}
div[data-testid="stMetricValue"]{color:#f3f8fc}
hr{border-color:var(--line)} footer{visibility:hidden}
</style>
""", unsafe_allow_html=True)

def header(k,t,d):
    st.markdown(f'<div class="kicker">{k}</div><div class="hero">{t}</div><div class="sub">{d}</div>',unsafe_allow_html=True)

def card(label,value,note):
    st.markdown(f'<div class="card"><div class="label">{label}</div><div class="value">{value}</div><div class="note">{note}</div></div>',unsafe_allow_html=True)

def map_points(df,lat,lon,tooltip,colour=[102,230,178,200],radius=18000):
    if df is None or df.empty:
        st.info("No mappable records returned by the selected source.")
        return
    df=df.dropna(subset=[lat,lon]).copy()
    if df.empty:
        st.info("No valid coordinates in this response.")
        return
    view=pdk.ViewState(latitude=float(df[lat].mean()),longitude=float(df[lon].mean()),zoom=1.05,pitch=0)
    layer=pdk.Layer("ScatterplotLayer",data=df,get_position=f"[{lon}, {lat}]",get_fill_color=colour,get_radius=radius,radius_min_pixels=4,radius_max_pixels=18,pickable=True,auto_highlight=True)
    st.pydeck_chart(pdk.Deck(layers=[layer],initial_view_state=view,map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",tooltip={"text":tooltip}),use_container_width=True)

with st.sidebar:
    st.markdown('<div class="aio-brand">ALL IN <span>ONE</span></div>',unsafe_allow_html=True)
    st.caption("THE ENTIRE WORLD. ONE PLATFORM.")
    st.markdown("---")
    workspace_views={
        "Overview":["Command Center","Global Map"],
        "News & Sports":["World News","Sports"],
        "Regional":["India"],
        "Transport":["Transport"],
        "Environment & Risk":["Weather & Air","Earthquakes","Global Alerts"],
        "Economy & Data":["World Economy","Global Search","Data Storage"],
        "System":["Sources & Status","About AIO"],
    }
    workspace=st.selectbox("WORKSPACE",list(workspace_views),index=0)
    page=st.selectbox("VIEW",workspace_views[workspace],index=0)
    st.markdown("---")
    with st.expander("Data principles"):
        st.caption("Public and permitted sources")
        st.caption("Source links and timestamps")
        st.caption("Forecast ≠ observation")
        st.caption("No fabricated live status")
    st.markdown('<span class="chip">PUBLIC DATA PLATFORM · 0.3</span>',unsafe_allow_html=True)

if page=="India":
    header("REGIONAL INTELLIGENCE / INDIA","India, in one view.","A dedicated India workspace combining city weather, air-quality model output, national headlines, regional earthquake events and airport reference data.")
    india_cities=["Bengaluru","Delhi","Mumbai","Chennai","Hyderabad","Kolkata","Pune"]
    with st.spinner("Loading India public-data signals..."):
        india_weather={city:get_weather(city) for city in india_cities}
        india_air={city:get_air_quality(city) for city in india_cities}
        india_news=get_news("India",10,"24h")
        india_eq=get_earthquakes("week")
        india_gdp=get_world_bank_indicator("IND","NY.GDP.MKTP.CD")
        india_population=get_world_bank_indicator("IND","SP.POP.TOTL")
    m1,m2,m3=st.columns(3)
    with m1:
        st.metric("Latest reported GDP",f"${india_gdp['value']/1e12:.2f}T" if india_gdp and india_gdp.get("value") else "—",
                  str(india_gdp.get("year")) if india_gdp else "World Bank annual series")
    with m2:
        st.metric("Latest reported population",f"{india_population['value']/1e9:.3f}B" if india_population and india_population.get("value") else "—",
                  str(india_population.get("year")) if india_population else "World Bank annual series")
    india_eq_count=0
    if not india_eq.empty:
        lat_values=pd.to_numeric(india_eq["latitude"],errors="coerce")
        lon_values=pd.to_numeric(india_eq["longitude"],errors="coerce")
        india_eq_count=int((lat_values.between(0,40)&lon_values.between(60,100)).sum())
    with m3:
        st.metric("Earthquakes in regional box · 7 days",f"{india_eq_count:,}","USGS event catalogue")
    st.markdown("#### Weather and air quality across major Indian cities")
    weather_cols=st.columns(4)
    for index,city in enumerate(india_cities):
        with weather_cols[index%4]:
            weather=india_weather.get(city)
            air=india_air.get(city)
            if weather:
                st.metric(city,f"{weather['temperature']} °C" if weather.get("temperature") is not None else "—",
                          f"Humidity {weather.get('humidity','—')}% · Wind {weather.get('wind_speed','—')} km/h")
                if air:
                    st.caption(f"European AQI {air.get('european_aqi','—')} · PM2.5 {air.get('pm2_5','—')} µg/m³")
            else:
                st.metric(city,"Unavailable","Open-Meteo did not return data")
    st.caption("Weather and air-quality values are Open-Meteo model outputs, not local ground-station measurements.")
    left,right=st.columns([1.2,0.8],gap="large")
    with left:
        st.markdown("#### India headlines")
        if india_news:
            for item in india_news[:8]:
                title=item.get("title") or "Untitled headline"
                url=item.get("url")
                st.markdown(f"**[{title}]({url})**" if url else f"**{title}**")
                st.caption(f"{item.get('publisher') or item.get('domain') or 'Publisher'} · {item.get('seendate') or 'Date unavailable'}")
        else:
            st.info("No India headlines were returned for the selected feed window.")
    with right:
        st.markdown("#### Recent regional earthquakes")
        if not india_eq.empty:
            india_events=india_eq.copy()
            india_events["lat"]=pd.to_numeric(india_events["latitude"],errors="coerce")
            india_events["lon"]=pd.to_numeric(india_events["longitude"],errors="coerce")
            india_events=india_events[india_events["lat"].between(0,40)&india_events["lon"].between(60,100)]
            if not india_events.empty:
                map_points(india_events,"lat","lon","{place}\nMagnitude: {magnitude}",[255,126,92,200],18000)
                st.dataframe(india_events[["time_utc","magnitude","place","depth_km"]].head(12),
                             use_container_width=True,hide_index=True)
            else:
                st.info("No events in the India regional bounding box were returned this week.")
        else:
            st.info("USGS earthquake feed is unavailable.")
    st.markdown("#### Indian airport network")
    india_airports=get_airports()
    if not india_airports.empty:
        india_airports=india_airports[india_airports["iso_country"].astype(str).str.upper()=="IN"]
        st.caption(f"{len(india_airports):,} major/medium scheduled-service airport reference points · OurAirports")
        st.dataframe(india_airports[["name","municipality","iata_code","icao_code"]].sort_values("name"),
                     use_container_width=True,hide_index=True)
    else:
        st.info("Airport reference data is temporarily unavailable.")

elif page=="Command Center":
    header("GLOBAL INTELLIGENCE / OVERVIEW","The world, in one view.","A unified workspace for public information, environmental signals, world events and economic indicators — with source transparency built in.")
    st.markdown(f'<span class="chip">SESSION · {datetime.now(timezone.utc).strftime("%d %b %Y · %H:%M UTC")}</span>',unsafe_allow_html=True)
    with st.spinner("Collecting public signals from connected providers..."):
        eq=get_earthquakes("day"); w=get_weather("Bengaluru"); news=get_news("world",8); econ=get_world_bank_indicator("WLD","NY.GDP.MKTP.CD")
    a,b,c,d=st.columns(4)
    with a: card("EARTHQUAKES / 24H",f"{len(eq):,}","USGS all-day feed")
    with b: card("BENGALURU TEMPERATURE",f"{w['temperature']} °C" if w and w.get("temperature") is not None else "—","Open-Meteo current model conditions")
    with c: card("NEWS ARTICLES",f"{len(news):,}","Google News RSS headlines")
    with d: card("WORLD GDP",f"${econ['value']/1e12:.2f}T" if econ and econ.get("value") else "—",f"World Bank · {econ['year']} current US$" if econ else "Latest available annual indicator")
    left,right=st.columns([1.2,.8],gap="large")
    with left:
        st.markdown('<div class="section">Earth activity</div><div class="note">Recent events in the official USGS all-day feed.</div>',unsafe_allow_html=True)
        if not eq.empty:
            eq["lat"]=pd.to_numeric(eq.latitude,errors="coerce"); eq["lon"]=pd.to_numeric(eq.longitude,errors="coerce")
            map_points(eq.head(300),"lat","lon","{place}\nMagnitude: {magnitude}\nDepth: {depth_km} km",[255,126,92,190],22000)
            st.caption(f"Source: USGS · Retrieved: {eq.attrs.get('retrieved_at','timestamp unavailable')}")
        else: st.info("USGS feed currently unavailable.")
    with right:
        st.markdown('<div class="section">World headlines</div><div class="note">Google News RSS headlines, linking to original publishers.</div>',unsafe_allow_html=True)
        if news:
            for item in news[:7]:
                st.markdown(f"**[{item.get('title') or 'Untitled article'}]({item.get('url')})**")
                st.caption(f"{item.get('domain','Publisher')} · {item.get('seendate','Date unavailable')}")
                st.markdown("---")
        else: st.info("No indexed articles returned.")
    st.caption("The dashboard only displays values returned by its providers. Data can be delayed, revised or temporarily unavailable.")

elif page=="Transport":
    header("GLOBAL MOBILITY / TRANSPORT INTELLIGENCE","Move across the world.","Explore air, road, rail and maritime information inside one transport workspace.")
    transport_mode=st.radio("TRANSPORT MODE",["By Air","By Road","By Water","By Train"],horizontal=True,key="aio_transport_mode")
    st.markdown("---")
    if transport_mode=="By Air":
        st.markdown("### Flight route planner")
        st.caption("Choose airports by name or code, select a travel date, and view OAG flight timings, available status and the scheduled route on the map.")

        airports = get_airports()
        if airports.empty or "iata_code" not in airports.columns:
            st.error("Airport directory is temporarily unavailable. Please try again later.")
        else:
            airport_options = airports.dropna(subset=["iata_code"]).copy()
            airport_options["iata_code"] = airport_options["iata_code"].astype(str).str.upper().str.strip()
            airport_options = airport_options[airport_options["iata_code"].str.fullmatch(r"[A-Z]{3}")]
            airport_options = airport_options.drop_duplicates(subset=["iata_code"]).sort_values(["name", "iata_code"])
            airport_options["label"] = airport_options.apply(
                lambda row: f"{row['name']} · {row.get('municipality') or row.get('iso_country') or 'Airport'} ({row['iata_code']})",
                axis=1
            )
            airport_labels = airport_options["label"].tolist()
            airport_lookup = dict(zip(airport_options["label"], airport_options["iata_code"]))
            label_by_code = dict(zip(airport_options["iata_code"], airport_options["label"]))
            default_from = next((i for i, label in enumerate(airport_labels) if "(BOM)" in label), 0)
            default_to = next((i for i, label in enumerate(airport_labels) if "(BLR)" in label), min(1, len(airport_labels)-1))

            with st.container(border=True):
                from_col, to_col = st.columns(2, gap="large")
                with from_col:
                    origin_label = st.selectbox(
                        "FROM", airport_labels, index=default_from, key="aio_air_from",
                        help="Type an airport name, city or IATA code to filter the list."
                    )
                with to_col:
                    destination_label = st.selectbox(
                        "TO", airport_labels, index=default_to, key="aio_air_to",
                        help="Type an airport name, city or IATA code to filter the list."
                    )
                date_col, action_col = st.columns([1, 1], vertical_alignment="bottom")
                with date_col:
                    flight_date = st.date_input("DEPARTURE DATE", value=datetime.now().date(), key="aio_air_date")
                with action_col:
                    search_flights = st.button(
                        "Search flights", key="aio_air_search", type="primary",
                        use_container_width=True
                    )

            if search_flights:
                origin_code = airport_lookup[origin_label]
                destination_code = airport_lookup[destination_label]
                st.session_state.pop("aio_air_route_result", None)
                st.session_state.pop("aio_air_selected_result", None)
                if origin_code == destination_code:
                    st.warning("Choose two different airports.")
                else:
                    with st.spinner(f"Searching direct flights and connecting itineraries from {origin_code} to {destination_code}..."):
                        result = search_route_flights(origin_code, destination_code, flight_date)
                        connection_result = search_connections(origin_code, destination_code, flight_date)
                    direct_flights = result.get("flights", [])
                    connection_items = connection_result.get("data", [])
                    if not direct_flights and not connection_items:
                        messages = [message for message in [result.get("error"), connection_result.get("error")] if message]
                        st.session_state["aio_air_route_error"] = " · ".join(messages) if messages else "No flights or connection itineraries were returned for this route and date."
                    else:
                        st.session_state.pop("aio_air_route_error", None)
                        st.session_state["aio_air_route_result"] = {
                            "origin": origin_code, "destination": destination_code,
                            "date": flight_date.isoformat(), "flights": direct_flights,
                            "connections": connection_items,
                            "provider": result.get("provider") or "OAG Flight Info",
                            "retrieved_at": result.get("retrieved_at"),
                            "connection_error": connection_result.get("error"),
                            "flight_error": result.get("error"),
                        }

            route_error = st.session_state.get("aio_air_route_error")
            if route_error:
                st.warning(route_error)
            saved_air = st.session_state.get("aio_air_route_result")
            if saved_air:
                st.markdown("---")
                origin_code = saved_air["origin"]
                destination_code = saved_air["destination"]
                st.markdown(f"#### {label_by_code.get(origin_code, origin_code)} → {label_by_code.get(destination_code, destination_code)}")
                flight_items = saved_air.get("flights", [])
                if not flight_items:
                    st.info("No direct flights were returned. Check the connecting itinerary options below or try another date.")
                if saved_air.get("connection_error") and not saved_air.get("connections"):
                    st.caption(f"Connecting itinerary feed: {saved_air['connection_error']}")
                if saved_air.get("flight_error") and saved_air.get("connections"):
                    st.caption(f"Direct flight feed: {saved_air['flight_error']}")
                if flight_items or saved_air.get("connections"):
                    def flight_text(value, preferred=("local", "time", "date", "value", "utc", "name", "code", "iata", "icao", "state")):
                        if isinstance(value, dict):
                            for key in preferred:
                                if key in value and value[key] not in (None, ""):
                                    return flight_text(value[key], preferred)
                            return "—"
                        if isinstance(value, list):
                            return ", ".join(filter(None, [flight_text(item, preferred) for item in value])) or "—"
                        return str(value) if value not in (None, "") else "—"

                    def airport_code(value):
                        if isinstance(value, dict):
                            code = value.get("code")
                            if isinstance(code, dict):
                                return str(code.get("iata") or code.get("icao") or code.get("faa") or "")
                            return str(value.get("iata") or value.get("station") or value.get("airport") or code or "")
                        return str(value or "")

                    summaries = []
                    for item in flight_items:
                        departure = item.get("departure") or {}
                        arrival = item.get("arrival") or {}
                        carrier = flight_text(item.get("carrier"))
                        number = flight_text(item.get("flightNumber"))
                        flight_id = f"{carrier} {number}".strip()
                        dep_time = flight_text(departure.get("time"))
                        arr_time = flight_text(arrival.get("time"))
                        dep_date = flight_text(departure.get("date"))
                        arr_date = flight_text(arrival.get("date"))
                        status_node = item.get("status") or item.get("flightStatus") or {}
                        status_text = flight_text(status_node.get("state") if isinstance(status_node, dict) else status_node)
                        intermediate = item.get("intermediateAirports") or []
                        stops = []
                        for stop in intermediate:
                            code = airport_code(stop.get("station") or stop.get("airport") or stop) if isinstance(stop, dict) else airport_code(stop)
                            if code:
                                stops.append(code.upper())
                        summaries.append({
                            "kind": "Direct / scheduled",
                            "label": f"{flight_id or 'Flight'} · {dep_time} → {arr_time}",
                            "flight": flight_id or "—",
                            "airline": carrier,
                            "departure": dep_time,
                            "departure_date": dep_date,
                            "arrival": arr_time,
                            "arrival_date": arr_date,
                            "duration": flight_text(item.get("elapsedTime")),
                            "stops": int(item.get("numberOfStops") or len(stops) or 0),
                            "stop_codes": stops,
                            "status": status_text,
                            "legs": [],
                            "raw": item,
                        })

                    connection_items = saved_air.get("connections", [])
                    for connection in connection_items:
                        legs = connection.get("legs") or connection.get("Legs") or []
                        if not legs:
                            first_leg = connection.get("leg1") or connection.get("Leg1") or connection.get("firstLeg") or {}
                            second_leg = connection.get("leg2") or connection.get("Leg2") or connection.get("secondLeg") or {}
                            legs = [leg for leg in [first_leg, second_leg] if leg]
                        if len(legs) < 2:
                            continue
                        leg_summaries = []
                        for leg in legs:
                            leg_departure = leg.get("departure") or {}
                            leg_arrival = leg.get("arrival") or {}
                            leg_origin = airport_code(leg_departure.get("airport") or leg_departure.get("cityCode"))
                            leg_destination = airport_code(leg_arrival.get("airport") or leg_arrival.get("cityCode"))
                            leg_carrier = flight_text(leg.get("carrierCode") or leg.get("carrier"))
                            leg_number = flight_text(leg.get("flightNumber"))
                            leg_summaries.append({
                                "flight": f"{leg_carrier} {leg_number}".strip(),
                                "from": leg_origin.upper(),
                                "to": leg_destination.upper(),
                                "departure": flight_text(leg_departure.get("localTime") or leg_departure.get("time")),
                                "arrival": flight_text(leg_arrival.get("localTime") or leg_arrival.get("time")),
                                "duration": flight_text(leg.get("elapsedTime")),
                            })
                        first = leg_summaries[0]
                        last = leg_summaries[-1]
                        hub_codes = [leg["to"] for leg in leg_summaries[:-1] if leg["to"]]
                        total_minutes = connection.get("elapsedTime")
                        duration_label = f"{total_minutes} min" if total_minutes not in (None, "") else "Not supplied"
                        hub_label = " / ".join(hub_codes) or "connection"
                        summaries.append({
                            "kind": "Connecting itinerary",
                            "label": f"1 stop via {hub_label} · {first['departure']} → {last['arrival']}",
                            "flight": " + ".join(leg["flight"] for leg in leg_summaries),
                            "airline": " · ".join(dict.fromkeys(leg["flight"].split(" ")[0] for leg in leg_summaries if leg["flight"])),
                            "departure": first["departure"],
                            "departure_date": flight_text(connection.get("startDate")),
                            "arrival": last["arrival"],
                            "arrival_date": flight_text(connection.get("endDate")),
                            "duration": duration_label,
                            "stops": len(leg_summaries) - 1,
                            "stop_codes": hub_codes,
                            "status": "Weekly schedule pattern · not live status",
                            "connection_time": connection.get("connectionTime"),
                            "legs": leg_summaries,
                            "raw": connection,
                        })

                    st.success(f"{len(summaries)} flight option(s) returned for {saved_air['date']}.")
                    st.caption(f"{saved_air.get('provider')} · Retrieved {saved_air.get('retrieved_at')} · Times are shown in local airport time where supplied by OAG.")
                    flight_labels = [item["label"] for item in summaries]
                    selected_label = st.selectbox("FLIGHT OPTIONS", flight_labels, key="aio_air_selected_flight")
                    selected_flight = summaries[flight_labels.index(selected_label)]

                    metric_cols = st.columns(4)
                    with metric_cols[0]:
                        st.metric("FLIGHT", selected_flight["flight"])
                    with metric_cols[1]:
                        st.metric("DEPARTURE", selected_flight["departure"], selected_flight["departure_date"])
                    with metric_cols[2]:
                        st.metric("ARRIVAL", selected_flight["arrival"], selected_flight["arrival_date"])
                    with metric_cols[3]:
                        st.metric("DURATION", selected_flight["duration"])

                    itinerary_codes = [origin_code] + selected_flight["stop_codes"] + [destination_code]
                    coordinate_lookup = {
                        str(row.iata_code).upper(): (float(row.longitude_deg), float(row.latitude_deg), str(row.name))
                        for row in airport_options.itertuples(index=False)
                        if pd.notna(row.longitude_deg) and pd.notna(row.latitude_deg)
                    }
                    route_points = []
                    for code in itinerary_codes:
                        if code in coordinate_lookup:
                            lon, lat, name = coordinate_lookup[code]
                            route_points.append({"code": code, "name": name, "longitude": lon, "latitude": lat})
                    if len(route_points) >= 2:
                        route_coords = [[point["longitude"], point["latitude"]] for point in route_points]
                        path_layer = pdk.Layer(
                            "PathLayer", data=[{"path": route_coords}], get_path="path",
                            get_color=[102, 230, 178, 230], get_width=5, width_min_pixels=3,
                        )
                        airport_layer = pdk.Layer(
                            "ScatterplotLayer", data=route_points,
                            get_position="[longitude, latitude]", get_fill_color=[255, 174, 92, 240],
                            get_radius=9000, radius_min_pixels=6, radius_max_pixels=13,
                            pickable=True, auto_highlight=True,
                        )
                        label_layer = pdk.Layer(
                            "TextLayer", data=route_points, get_position="[longitude, latitude]",
                            get_text="code", get_size=15, get_color=[238, 246, 252, 255],
                            get_pixel_offset=[0, -15], size_min_pixels=12, size_max_pixels=18,
                        )
                        route_view = pdk.ViewState(
                            latitude=sum(point["latitude"] for point in route_points) / len(route_points),
                            longitude=sum(point["longitude"] for point in route_points) / len(route_points),
                            zoom=3.5, pitch=0,
                        )
                        st.markdown("##### Scheduled flight route")
                        st.pydeck_chart(pdk.Deck(
                            layers=[path_layer, airport_layer, label_layer],
                            initial_view_state=route_view,
                            map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
                            tooltip={"text": "{name} · {code}"},
                        ), use_container_width=True)
                        st.caption("The line connects the scheduled airport stops. It is an itinerary map, not a live aircraft position or exact flight-track feed.")
                    else:
                        st.info("Flight timings are available, but airport coordinates for this route could not be matched to the map.")

                    st.markdown("##### Itinerary")
                    itinerary_rows = [{
                        "Leg": index + 1,
                        "Airport": point["name"],
                        "Code": point["code"],
                        "Role": "Origin" if index == 0 else ("Destination" if index == len(route_points)-1 else "Stopover"),
                    } for index, point in enumerate(route_points)]
                    if itinerary_rows:
                        st.dataframe(pd.DataFrame(itinerary_rows), use_container_width=True, hide_index=True)
                    else:
                        st.caption(f"{origin_code} → {destination_code}")

                    st.markdown("##### Flight details")
                    st.write(f"**Type:** {selected_flight['kind']}  ·  **Airline:** {selected_flight['airline'] or 'Not supplied'}  ·  **Stops:** {selected_flight['stops']}  ·  **Status:** {selected_flight['status']}")
                    if selected_flight["legs"]:
                        st.markdown("##### Connecting flight legs")
                        leg_frame = pd.DataFrame([{
                            "Leg": index + 1, "Flight": leg["flight"], "From": leg["from"],
                            "Departure": leg["departure"], "To": leg["to"],
                            "Arrival": leg["arrival"], "Duration": leg["duration"],
                        } for index, leg in enumerate(selected_flight["legs"])])
                        st.dataframe(leg_frame, use_container_width=True, hide_index=True)
                        if selected_flight.get("connection_time") not in (None, ""):
                            st.caption(f"Scheduled connection time: {selected_flight['connection_time']} minutes. OAG connection records are refreshed weekly and are not live flight status or ticket availability.")
                    else:
                        st.caption("Flight schedule and status are only as current as the OAG response. If status is not supplied for a flight, it is shown as unavailable rather than inferred.")
            st.caption("Airport names and coordinates: OurAirports reference dataset. Flight schedules and available operational status: OAG Flight Info API v2.")
    elif transport_mode=="By Road":
        st.markdown("### Road route planner")
        st.caption("Compare routes for different travel modes using OpenStreetMap-based routing. Route duration is a baseline estimate; live traffic, road closures, tolls and restrictions are not included.")
        mode_labels = {
            "Car": "car",
            "Motorcycle (car-road approximation)": "motorcycle",
            "Bicycle": "bicycle",
            "Walking": "walking",
        }
        road_mode_label = st.selectbox("TRAVEL MODE", list(mode_labels), key="aio_road_mode")
        road_left, road_right = st.columns([1, 1], gap="medium")
        with road_left:
            road_origin = st.text_input("FROM", placeholder="Search starting place", key="aio_road_origin")
        with road_right:
            road_destination = st.text_input("TO", placeholder="Search destination", key="aio_road_destination")
        road_submit = st.button("Find route", key="aio_road_route", type="primary", use_container_width=True)
        if road_submit:
            if not road_origin.strip() or not road_destination.strip():
                st.warning("Enter both the starting point and destination.")
            else:
                with st.spinner(f"Calculating {road_mode_label.lower()} route..."):
                    road_result = get_road_route(road_origin, road_destination, mode_labels[road_mode_label])
                if not road_result:
                    st.warning("A route could not be returned. Check the place names or try again later; the public routing service may be busy.")
                else:
                    r1, r2, r3 = st.columns(3)
                    with r1:
                        st.metric("DISTANCE", f"{road_result['distance_km']:,.1f} km")
                    with r2:
                        st.metric("ESTIMATED DURATION", f"{road_result['duration_minutes']/60:.1f} hr",
                                  f"{road_result['duration_minutes']:.0f} min · base routing estimate")
                    with r3:
                        st.metric("MODE", road_mode_label)
                    route_path = road_result["coordinates"]
                    route_frame = pd.DataFrame(route_path, columns=["longitude", "latitude"])
                    route_layers = [
                        pdk.Layer("PathLayer", data=[{"path": route_path}],
                                  get_path="path", get_color=[102, 230, 178, 220],
                                  get_width=5, width_min_pixels=3, pickable=False),
                        pdk.Layer("ScatterplotLayer",
                                  data=pd.DataFrame([
                                      {"longitude": route_path[0][0], "latitude": route_path[0][1], "point": "Start"},
                                      {"longitude": route_path[-1][0], "latitude": route_path[-1][1], "point": "Destination"},
                                  ]),
                                  get_position="[longitude, latitude]", get_fill_color=[255, 174, 92, 230],
                                  get_radius=700, radius_min_pixels=6, radius_max_pixels=12,
                                  pickable=True, auto_highlight=True),
                    ]
                    route_view = pdk.ViewState(
                        latitude=float(route_frame["latitude"].mean()),
                        longitude=float(route_frame["longitude"].mean()), zoom=6, pitch=0
                    )
                    st.pydeck_chart(pdk.Deck(
                        layers=route_layers, initial_view_state=route_view,
                        map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
                        tooltip={"text": "{point}"}
                    ), use_container_width=True)
                    st.caption(f"{road_result['origin']['display_name']} → {road_result['destination']['display_name']}")
                    st.caption(f"Source: {road_result['provider']} · Retrieved {road_result['retrieved_at']}. Motorcycle uses the public car-road profile as an approximation.")
        st.markdown("---")
        st.caption("Routing profiles: car, bicycle and walking. Motorcycle uses a car-road approximation. Public routing and geocoding usage limits apply; this is not a live-traffic navigation service.")

    elif transport_mode=="By Water":
        st.markdown("### Port-to-port maritime planner")
        st.caption("Choose two ports to view their sea-distance reference, map route and nearby live AIS vessel reports.")

        ports = get_world_ports()
        if ports.empty:
            st.error(ports.attrs.get("error", "The worldwide port directory is temporarily unavailable."))
        else:
            port_options = ports.drop_duplicates(subset=["label"]).copy()
            port_labels = port_options["label"].tolist()
            port_lookup = {row["label"]: row for _, row in port_options.iterrows()}
            default_from = next((i for i, label in enumerate(port_labels) if "Mumbai" in label), 0)
            default_to = next((i for i, label in enumerate(port_labels) if "Singapore" in label), min(1, len(port_labels)-1))

            with st.container(border=True):
                port_from_col, port_to_col = st.columns(2, gap="large")
                with port_from_col:
                    origin_port_label = st.selectbox(
                        "FROM PORT", port_labels, index=default_from,
                        key="aio_water_from", help="Type a port name or country to filter."
                    )
                with port_to_col:
                    destination_port_label = st.selectbox(
                        "TO PORT", port_labels, index=default_to,
                        key="aio_water_to", help="Type a port name or country to filter."
                    )
                water_search = st.button(
                    "Explore sea route", key="aio_water_search",
                    type="primary", use_container_width=True
                )

            if water_search:
                origin_port = port_lookup[origin_port_label]
                destination_port = port_lookup[destination_port_label]
                st.session_state.pop("aio_water_route", None)
                if origin_port_label == destination_port_label:
                    st.warning("Choose two different ports.")
                else:
                    origin_lat, origin_lon = float(origin_port["LATITUDE"]), float(origin_port["LONGITUDE"])
                    destination_lat, destination_lon = float(destination_port["LATITUDE"]), float(destination_port["LONGITUDE"])
                    distance_km = great_circle_distance_km(origin_lat, origin_lon, destination_lat, destination_lon)
                    with st.spinner("Loading AIS reports around both ports..."):
                        origin_vessels = get_live_vessels_near_port(origin_lat, origin_lon, 100)
                        destination_vessels = get_live_vessels_near_port(destination_lat, destination_lon, 100)
                    st.session_state["aio_water_route"] = {
                        "origin": {
                            "label": origin_port_label, "name": origin_port["PORT_NAME"],
                            "country": origin_port["COUNTRY"], "latitude": origin_lat, "longitude": origin_lon,
                            "harbor_size": origin_port.get("HARBORSIZE"), "harbor_type": origin_port.get("HARBORTYPE"),
                        },
                        "destination": {
                            "label": destination_port_label, "name": destination_port["PORT_NAME"],
                            "country": destination_port["COUNTRY"], "latitude": destination_lat, "longitude": destination_lon,
                            "harbor_size": destination_port.get("HARBORSIZE"), "harbor_type": destination_port.get("HARBORTYPE"),
                        },
                        "distance_km": distance_km,
                        "path": great_circle_path(origin_lat, origin_lon, destination_lat, destination_lon),
                        "origin_vessels": origin_vessels,
                        "destination_vessels": destination_vessels,
                    }

            water_route = st.session_state.get("aio_water_route")
            if water_route:
                st.markdown("---")
                origin = water_route["origin"]
                destination = water_route["destination"]
                st.markdown(f"#### {origin['label']} → {destination['label']}")
                distance_km = water_route["distance_km"]
                origin_vessels = water_route["origin_vessels"]
                destination_vessels = water_route["destination_vessels"]
                all_vessels = []
                for port_name, result in [("Near origin", origin_vessels), ("Near destination", destination_vessels)]:
                    for vessel in result.get("vessels", []):
                        vessel = dict(vessel)
                        vessel["near_port"] = port_name
                        all_vessels.append(vessel)
                if all_vessels:
                    vessel_frame = pd.DataFrame(all_vessels)
                    if "mmsi" in vessel_frame.columns:
                        vessel_frame = vessel_frame.drop_duplicates(subset=["mmsi"], keep="first")
                else:
                    vessel_frame = pd.DataFrame(columns=[
                        "mmsi", "imo", "name", "vessel_type", "latitude", "longitude",
                        "speed_knots", "course_deg", "destination", "timestamp", "near_port"
                    ])

                water_metrics = st.columns(4)
                with water_metrics[0]:
                    st.metric("SEA DISTANCE", f"{distance_km:,.0f} km")
                with water_metrics[1]:
                    st.metric("NAUTICAL MILES", f"{distance_km / 1.852:,.0f} nm")
                with water_metrics[2]:
                    st.metric("VESSELS NEAR ORIGIN", f"{len(origin_vessels.get('vessels', [])):,}")
                with water_metrics[3]:
                    st.metric("VESSELS NEAR DESTINATION", f"{len(destination_vessels.get('vessels', [])):,}")

                port_points = [
                    {"name": origin["name"], "country": origin["country"], "longitude": origin["longitude"], "latitude": origin["latitude"], "point_type": "Origin port"},
                    {"name": destination["name"], "country": destination["country"], "longitude": destination["longitude"], "latitude": destination["latitude"], "point_type": "Destination port"},
                ]
                layers = [
                    pdk.Layer(
                        "PathLayer", data=[{"path": water_route["path"]}],
                        get_path="path", get_color=[102, 230, 178, 225],
                        get_width=4, width_min_pixels=3,
                    ),
                    pdk.Layer(
                        "ScatterplotLayer", data=port_points,
                        get_position="[longitude, latitude]", get_fill_color=[255, 174, 92, 245],
                        get_radius=12000, radius_min_pixels=7, radius_max_pixels=15,
                        pickable=True, auto_highlight=True,
                    ),
                ]
                if not vessel_frame.empty:
                    layers.append(pdk.Layer(
                        "ScatterplotLayer", data=vessel_frame,
                        get_position="[longitude, latitude]", get_fill_color=[92, 174, 255, 220],
                        get_radius=5000, radius_min_pixels=4, radius_max_pixels=10,
                        pickable=True, auto_highlight=True,
                    ))
                route_view = pdk.ViewState(
                    latitude=(origin["latitude"] + destination["latitude"]) / 2,
                    longitude=(origin["longitude"] + destination["longitude"]) / 2,
                    zoom=2.4, pitch=0,
                )
                st.pydeck_chart(pdk.Deck(
                    layers=layers, initial_view_state=route_view,
                    map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
                    tooltip={"text": "{name} · {point_type}"},
                ), use_container_width=True)
                st.caption("Blue points are vessels with recent AIS reports within 100 km of either selected port. The green line is the great-circle distance reference, not a navigable shipping lane.")

                if not vessel_frame.empty:
                    st.markdown("##### Nearby live vessel reports")
                    display_vessels = vessel_frame.rename(columns={
                        "mmsi": "MMSI", "imo": "IMO", "name": "Vessel",
                        "vessel_type": "Type", "speed_knots": "Speed (knots)",
                        "course_deg": "Course (°)", "destination": "AIS destination",
                        "timestamp": "Last AIS report", "near_port": "Coverage area",
                    })
                    display_columns = [column for column in [
                        "Vessel", "Type", "MMSI", "IMO", "AIS destination",
                        "Speed (knots)", "Course (°)", "Last AIS report", "Coverage area"
                    ] if column in display_vessels.columns]
                    st.dataframe(display_vessels[display_columns], use_container_width=True, hide_index=True)
                else:
                    errors = [result.get("error") for result in [origin_vessels, destination_vessels] if result.get("error")]
                    if errors:
                        st.warning(" · ".join(errors))
                    else:
                        st.info("No AIS vessels were reported within 100 km of these ports at the time of the query.")

                st.caption(f"Port directory: NGA World Port Index · Loaded {ports.attrs.get('retrieved_at', 'timestamp unavailable')}. Vessel reports: Facha.dev public AIS API · Results are receiver-coverage dependent.")
                st.caption("AIO does not infer ship departure/arrival times or voyage duration. AIS destinations are crew-entered and may be blank or stale. The displayed sea distance is not a navigational route.")

    else:
        st.markdown("### Live trains between stations")
        st.caption("Choose an origin and destination station, then search trains for a travel date. Station names are searchable in both boxes; live tracking details are available for a selected train.")
        station_result = get_railradar_station_directory()
        station_rows = station_result.get("stations", [])
        if station_result.get("error"):
            st.error(station_result["error"])
        elif not station_rows:
            st.warning("RailRadar did not return a station directory. Check the API key and provider availability.")
        else:
            station_labels = [f"{row['name']} · {row['code']}" for row in station_rows]
            station_lookup = {f"{row['name']} · {row['code']}": row for row in station_rows}
            with st.container(border=True):
                st.markdown("#### Plan your rail journey")
                from_col, to_col = st.columns(2, vertical_alignment="bottom")
                with from_col:
                    from_label = st.selectbox("FROM STATION", station_labels, index=0,
                                               key="aio_rail_from_station",
                                               help="Type a station name or code to filter the list.")
                with to_col:
                    to_label = st.selectbox("TO STATION", station_labels,
                                             index=min(1, len(station_labels)-1),
                                             key="aio_rail_to_station",
                                             help="Type a station name or code to filter the list.")
                travel_date = st.date_input("JOURNEY DATE", value=datetime.now().date(), key="aio_rail_date")
                category_options = ["All trains", "Premium", "Express", "Passenger", "Special", "Local"]
                train_category = st.selectbox("TRAIN CATEGORY", category_options, key="aio_rail_category")
                city_wide = st.checkbox("Include other stations in both cities", value=False,
                                        help="Expands the search to nearby stations grouped by metropolitan area.")
                rail_search = st.button("Search trains", key="aio_rail_search", type="primary", use_container_width=True)
            if rail_search:
                origin_station = station_lookup[from_label]
                destination_station = station_lookup[to_label]
                st.session_state.pop("aio_rail_last_result", None)
                st.session_state.pop("aio_rail_live_detail", None)
                if origin_station["code"] == destination_station["code"]:
                    st.warning("Choose two different stations.")
                else:
                    category = None if train_category == "All trains" else train_category
                    with st.spinner("Searching RailRadar for trains and live departure information..."):
                        rail_result = get_railradar_trains_between(
                            origin_station["code"], destination_station["code"],
                            travel_date.isoformat(), category, city_wide, True
                        )
                    if rail_result.get("error"):
                        st.error(rail_result["error"])
                    else:
                        rail_data = rail_result.get("data") or {}
                        trains = rail_data.get("trains") or []
                        st.session_state["aio_rail_last_result"] = {
                            "origin": origin_station, "destination": destination_station,
                            "date": travel_date.isoformat(), "trains": trains,
                            "meta": rail_result.get("meta") or {}
                        }
            saved_rail = st.session_state.get("aio_rail_last_result")
            if saved_rail:
                st.markdown("---")
                st.markdown(f"#### {saved_rail['origin']['name']} → {saved_rail['destination']['name']}")
                trains = saved_rail.get("trains", [])
                if not trains:
                    st.info("No direct trains were returned for this station pair and date.")
                else:
                    st.success(f"{len(trains)} train service(s) returned · {saved_rail['date']}")
                    rows = []
                    for item in trains:
                        train = item.get("train") or {}
                        source = item.get("from") or {}
                        target = item.get("to") or {}
                        live = item.get("live") or {}
                        rows.append({
                            "Train": train.get("number", "—"),
                            "Train name": train.get("name", "—"),
                            "Type": train.get("type", "—"),
                            "Departure": source.get("departure", "—"),
                            "Arrival": target.get("arrival", "—"),
                            "Duration (min)": item.get("duration", "—"),
                            "Distance (km)": item.get("distance", "—"),
                            "Live status at origin": live.get("status") or live.get("type") or "Not supplied",
                            "Delay (min)": live.get("delayMinutes", "—"),
                        })
                    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
                    train_options = {
                        f"{(item.get('train') or {}).get('number','—')} · {(item.get('train') or {}).get('name','Train')}": item
                        for item in trains
                    }
                    selected_train_label = st.selectbox("SELECT A TRAIN FOR LIVE TRACKING", list(train_options),
                                                        key="aio_rail_selected_train")
                    selected_train_item = train_options[selected_train_label]
                    selected_train = selected_train_item.get("train") or {}
                    live_col, track_col = st.columns([1, 1], vertical_alignment="center")
                    with live_col:
                        st.caption("Live tracking is a separate provider request and uses API quota.")
                    with track_col:
                        if saved_rail["date"] == datetime.now().date().isoformat():
                            track_now = st.button("Load live train status", key="aio_rail_track", use_container_width=True)
                        else:
                            track_now = False
                            st.caption("Live tracking is available for today's running only. This search date is a timetable lookup.")
                    if track_now:
                        with st.spinner(f"Fetching live status for train {selected_train.get('number','')}..."):
                            live_result = get_railradar_live_train(
                                str(selected_train.get("number", "")), saved_rail["date"]
                            )
                        if live_result.get("error"):
                            st.warning(live_result["error"])
                        else:
                            live_data = live_result.get("data") or {}
                            st.session_state["aio_rail_live_detail"] = live_data
                    live_detail = st.session_state.get("aio_rail_live_detail")
                    if live_detail and str(live_detail.get("trainNumber")) == str(selected_train.get("number")):
                        st.markdown("##### Live running status")
                        lm1, lm2, lm3, lm4 = st.columns(4)
                        with lm1:
                            st.metric("RUN STATUS", str(live_detail.get("status", "—")).replace("-", " ").title())
                        with lm2:
                            delay = live_detail.get("delayMinutes")
                            st.metric("DELAY", f"{delay} min" if delay is not None else "—")
                        with lm3:
                            current = live_detail.get("currentLocation") or {}
                            st.metric("CURRENT STATION", current.get("stationName") or current.get("stationCode") or "—")
                        with lm4:
                            next_halt = live_detail.get("nextHalt") or {}
                            st.metric("NEXT HALT", next_halt.get("stationName") or next_halt.get("stationCode") or "—")
                        st.caption(f"Provider update: {live_detail.get('lastUpdatedAt','not supplied')} · Tracking mode: {live_detail.get('trackingMode','not supplied')} · isLive={live_detail.get('isLive',False)}")
                        route_stops = live_detail.get("route") or []
                        if route_stops:
                            route_rows = [{
                                "Stop": stop.get("sequence"),
                                "Station": stop.get("stationName") or stop.get("stationCode"),
                                "Arrival": stop.get("actualArrival") or stop.get("scheduledArrival") or "—",
                                "Departure": stop.get("actualDeparture") or stop.get("scheduledDeparture") or "—",
                                "Status": stop.get("status") or "—",
                                "Delay (min)": stop.get("delayArrival", stop.get("delayDeparture", "—")),
                                "Platform": stop.get("platform") or "—",
                            } for stop in route_stops]
                            st.markdown("##### Train route and stop-by-stop status")
                            st.dataframe(pd.DataFrame(route_rows), use_container_width=True, hide_index=True)
                        exceptions = live_detail.get("exceptions") or []
                        if exceptions:
                            st.warning("Provider-reported train exceptions")
                            st.dataframe(pd.json_normalize(exceptions), use_container_width=True, hide_index=True)
                        if not live_detail.get("isLive"):
                            st.info("The provider returned train information, but did not mark this response as live telemetry.")
                    st.caption(f"Source: RailRadar API · Search metadata: {saved_rail.get('meta',{}).get('timestamp','not supplied')}. Live signals depend on provider coverage and rider telemetry.")



elif page=="Global Map":
    header("GEOSPATIAL / EXPLORER","Global event map.","Explore recent USGS earthquake events and configured city reference points. This is an event explorer, not a turn-by-turn navigation service.")
    period=st.selectbox("Earthquake time window",["hour","day","week","month"],index=1)
    minimum=st.slider("Minimum magnitude",0.0,7.0,0.0,0.5)
    eq=get_earthquakes(period)
    if not eq.empty:
        eq["magnitude_num"]=pd.to_numeric(eq.magnitude,errors="coerce")
        eq=eq[eq.magnitude_num.fillna(0)>=minimum].copy()
        eq["lat"]=pd.to_numeric(eq.latitude,errors="coerce"); eq["lon"]=pd.to_numeric(eq.longitude,errors="coerce")
        st.markdown(f'<span class="chip">{len(eq):,} EVENTS IN SELECTED FEED</span>',unsafe_allow_html=True)
        map_points(eq,"lat","lon","{place}\nMagnitude: {magnitude}\nDepth: {depth_km} km",[255,120,85,200],22000)
        st.dataframe(eq[["time_utc","magnitude","place","depth_km","url"]],use_container_width=True,hide_index=True)
        st.caption("Source: USGS ComCat GeoJSON. Event times are source-reported UTC times.")
    else: st.warning("Earthquake feed unavailable.")
    st.markdown("#### Global airport network")
    st.write("Major and medium airports with scheduled-service designation, shown as infrastructure reference points. These markers do not indicate current airport operations or live flights.")
    show_airports=st.checkbox("Show scheduled-service airports",value=True)
    if show_airports:
        airports=get_airports()
        if not airports.empty:
            airport_region=st.selectbox("Airport region",["Worldwide","India only"],key="aio_airport_region")
            if airport_region=="India only":
                airports=airports[airports["iso_country"].astype(str).str.upper()=="IN"].copy()
            st.markdown(f'<span class="chip">{len(airports):,} AIRPORT REFERENCE POINTS · {airport_region.upper()}</span>',unsafe_allow_html=True)
            if not airports.empty:
                airport_view=airports.rename(columns={"latitude_deg":"latitude","longitude_deg":"longitude"})
                map_points(airport_view,"latitude","longitude","{name}\\n{municipality}, {iso_country}\\nIATA: {iata_code} · ICAO: {icao_code}",[92,174,255,175],9000)
                st.dataframe(airports[["name","municipality","iso_country","iata_code","icao_code","type"]].head(100),use_container_width=True,hide_index=True)
                st.caption("Showing the first 100 airport rows in the table; all filtered airport locations are included in the map.")
            else:
                st.info("No airports matched this region in the current reference dataset.")
            st.caption(f"OurAirports public-domain data · Retrieved: {airports.attrs.get('retrieved_at','timestamp unavailable')} · {airports.attrs.get('source_url','')}")
        else:
            st.warning("OurAirports data could not be retrieved. Try again later.")
    st.markdown("#### Configured city reference points")
    cities=pd.DataFrame([{"city":name,"latitude":xy[0],"longitude":xy[1]} for name,xy in CITY_CATALOG.items()])
    map_points(cities,"latitude","longitude","{city}",[102,230,178,210],48000)

elif page=="Weather & Air":
    header("ENVIRONMENT / WEATHER","Atmospheric conditions.","Current model conditions, forecast outlook and air-quality model values. Forecasts and model outputs are not presented as ground-station observations.")
    city=st.selectbox("Select a city",list(CITY_CATALOG))
    with st.spinner(f"Loading {city} weather and air-quality..."):
        w=get_weather(city); aq=get_air_quality(city)
    if w:
        cols=st.columns(4)
        vals=[("Temperature",w.get("temperature"),"°C"),("Humidity",w.get("humidity"),"%"),("Wind speed",w.get("wind_speed"),"km/h"),("Precipitation",w.get("precipitation"),"mm")]
        for col,(name,val,unit) in zip(cols,vals):
            with col: st.metric(name,f"{val} {unit}" if val is not None else "—")
        st.caption(f"Current model conditions · {w.get('time')} · {w.get('timezone')} · Open-Meteo · Retrieved {w.get('retrieved_at')}")
        if w.get("daily"):
            df=pd.DataFrame(w["daily"]).set_index("date")
            st.markdown("#### 7-day forecast · temperature")
            st.line_chart(df[["temperature_max","temperature_min"]],color=["#66e6b2","#7da8ff"])
            st.dataframe(df.reset_index(),use_container_width=True,hide_index=True)
    else: st.warning("Weather service did not return usable data.")
    st.markdown("#### Air quality")
    if aq:
        q1,q2,q3=st.columns(3)
        with q1: st.metric("European AQI",aq.get("european_aqi","—"))
        with q2: st.metric("PM2.5",f"{aq.get('pm2_5','—')} µg/m³")
        with q3: st.metric("PM10",f"{aq.get('pm10','—')} µg/m³")
        st.caption(f"Open-Meteo Air Quality · model output · {aq.get('time')} · Retrieved {aq.get('retrieved_at')}")
    else: st.info("Air-quality output unavailable.")
    st.markdown("#### Configured cities")
    st.dataframe(pd.DataFrame([{"City":k,"Latitude":v[0],"Longitude":v[1]} for k,v in CITY_CATALOG.items()]),use_container_width=True,hide_index=True)

elif page=="Earthquakes":
    header("EARTH SYSTEM / SEISMIC ACTIVITY","Earthquake catalogue.","Recent events reported in the USGS ComCat system. Magnitude and depth may be revised as event solutions are updated.")
    period=st.selectbox("Time range",["hour","day","week","month"],index=1)
    minimum=st.slider("Minimum magnitude",0.0,8.0,2.5,0.5)
    eq=get_earthquakes(period)
    if not eq.empty:
        eq["magnitude_num"]=pd.to_numeric(eq.magnitude,errors="coerce")
        out=eq[eq.magnitude_num.fillna(0)>=minimum]
        a,b,c=st.columns(3)
        with a: st.metric("Events in feed",len(eq))
        with b: st.metric("After filter",len(out))
        with c: st.metric("Largest magnitude",f"{eq.magnitude_num.max():.1f}" if eq.magnitude_num.notna().any() else "—")
        st.dataframe(out[["time_utc","magnitude","place","depth_km","status","url"]],use_container_width=True,hide_index=True)
        st.download_button("Download filtered events CSV",out.to_csv(index=False).encode(),"aio_earthquakes.csv","text/csv")
        st.caption(f"USGS GeoJSON · Retrieved {eq.attrs.get('retrieved_at','not supplied')}")
    else: st.error("USGS earthquake feed unavailable.")

elif page=="Global Alerts":
    header("GLOBAL RISK / MULTI-HAZARD MONITOR","Disaster alerts worldwide.","Recent earthquake, tropical cyclone, flood, volcano, drought and wildfire alerts from the Global Disaster Awareness and Coordination System (GDACS). Alert levels are provider classifications, not a prediction of local impact.")
    alert_days=st.selectbox("Time window",[7,14,30,60,90],index=2,format_func=lambda value:f"Last {value} days")
    with st.spinner("Loading global hazard alerts from GDACS..."):
        alerts=get_disaster_alerts(alert_days)
    if alerts.empty:
        st.warning("GDACS did not return alert records. The provider may be temporarily unavailable; retry later.")
        st.caption("Source: GDACS public events API · https://www.gdacs.org/")
    else:
        left,right=st.columns(2)
        with left:
            level_options=["All levels","Red","Orange","Green"]
            selected_levels=st.multiselect("Alert level",level_options[1:],default=["Red","Orange"])
        with right:
            type_options=sorted([value for value in alerts["event_type"].dropna().unique() if value])
            selected_types=st.multiselect("Hazard type",type_options,default=type_options,
                                          format_func=lambda value:{"EQ":"Earthquake","TC":"Tropical cyclone","FL":"Flood","VO":"Volcano","DR":"Drought","WF":"Wildfire"}.get(value,value))
        visible=alerts.copy()
        if selected_levels:
            visible=visible[visible["alert_level"].str.lower().isin([value.lower() for value in selected_levels])]
        if selected_types:
            visible=visible[visible["event_type"].isin(selected_types)]
        m1,m2,m3=st.columns(3)
        with m1: st.metric("Events in selected window",f"{len(alerts):,}")
        with m2: st.metric("Matching filters",f"{len(visible):,}")
        with m3: st.metric("Red alerts in feed",f"{int((alerts['alert_level'].str.lower()=='red').sum()):,}")
        st.caption(f"Retrieved {alerts['retrieved_at'].iloc[0]} · GDACS event feed · {alert_days}-day query")
        if not visible.empty:
            map_points(visible,"latitude","longitude","{event_name}\n{alert_level} · {event_type}\n{country}",[255,139,80,210],35000)
            display=visible[["alert_level","event_type","event_name","country","from_date","to_date","latitude","longitude"]].copy()
            display["hazard"]=display["event_type"].map({"EQ":"Earthquake","TC":"Tropical cyclone","FL":"Flood","VO":"Volcano","DR":"Drought","WF":"Wildfire"}).fillna(display["event_type"])
            display=display[["alert_level","hazard","event_name","country","from_date","to_date","latitude","longitude"]]
            st.dataframe(display,use_container_width=True,hide_index=True)
            st.download_button("Download filtered alerts CSV",visible.to_csv(index=False).encode("utf-8"),
                               "aio_global_disaster_alerts.csv","text/csv")
            st.markdown("#### Event reports")
            for _,event in visible.head(12).iterrows():
                st.markdown(f"- **{event['alert_level']} · {event['event_name']}** — {event['country']} · [GDACS report]({event['url']})")
        else:
            st.info("No events match the selected filters. Try selecting another alert level or hazard type.")
        st.caption("GDACS attribution: Global Disaster Awareness and Coordination System. Event coordinates and classifications are supplied by GDACS; AIO does not independently verify impact or issue emergency instructions.")

elif page=="World News":
    header("INFORMATION / NEWS INDEX","World news search.","Search headlines via Google News RSS. Publisher thumbnails appear beside stories when supplied by the feed.")
    with st.form("news_search"):
        query=st.text_input("Search terms",value=st.session_state.get("news_query","world"))
        period=st.selectbox("Time window",["24h","48h","72h","7d"])
        submitted=st.form_submit_button("Search coverage")
    if submitted: st.session_state.news_query=query
    query=st.session_state.get("news_query","world")
    with st.spinner("Searching Google News RSS..."): items=get_news(query,30,period)
    if items:
        for item in items:
            url=item.get("url")
            image_url=item.get("image_url")
            if image_url:
                image_col, content_col=st.columns([1,3],gap="medium")
                with image_col:
                    st.image(image_url,use_container_width=True)
                with content_col:
                    st.markdown(f"### [{item.get('title') or 'Untitled article'}]({url})" if url else f"### {item.get('title')}")
                    st.write(f"{item.get('publisher',item.get('domain','Publisher'))} · {item.get('seendate','Date unavailable')}")
                    st.caption("Google News RSS · Publisher image supplied by the feed.")
            else:
                st.markdown(f"### [{item.get('title') or 'Untitled article'}]({url})" if url else f"### {item.get('title')}")
                st.write(f"{item.get('publisher',item.get('domain','Publisher'))} · {item.get('seendate','Date unavailable')}")
                st.caption("Google News RSS · No preview image supplied for this story.")
            st.markdown("---")
        st.download_button("Download news headlines CSV",pd.DataFrame(items).to_csv(index=False).encode(),"aio_news_index.csv","text/csv")
    else:
        st.warning("No news articles are available for this search right now.")
        diagnostic=st.session_state.get("aio_news_diagnostic","")
        if diagnostic: st.error(diagnostic)
        st.caption("Try a narrower topic or retry later. AIO will not insert sample headlines into a live news feed.")

elif page=="Sports":
    header("GLOBAL SPORTS / LIVE SCOREBOARD","Sports across the world.","Follow match scores, recent results and listed fixtures across cricket, football, basketball and tennis. Availability and match coverage depend on the sports data provider.")
    sport_label=st.selectbox("Choose a sport",list(SPORTS))
    sport=SPORTS[sport_label]
    limit=st.select_slider("Matches to display",options=[10,20,30,40,50],value=30)
    with st.spinner(f"Loading {sport_label.lower()} matches..."):
        matches=get_sports_matches(sport,limit)
    if matches:
        live=[m for m in matches if str(m.get("status","")).lower() in {"live","inplay","in_play"}]
        upcoming=[m for m in matches if str(m.get("status","")).lower() in {"notstarted","scheduled","upcoming"}]
        finished=[m for m in matches if str(m.get("status","")).lower() in {"finished","ft","ended"}]
        c1,c2,c3=st.columns(3)
        with c1: st.metric("Live",len(live))
        with c2: st.metric("Upcoming",len(upcoming))
        with c3: st.metric("Finished",len(finished))
        status_filter=st.selectbox("Filter matches",["All matches","Live","Upcoming","Finished"])
        if status_filter=="Live": visible=live
        elif status_filter=="Upcoming": visible=upcoming
        elif status_filter=="Finished": visible=finished
        else: visible=matches
        competitions=sorted({str(match.get("competition") or "Competition unavailable") for match in matches})
        selected_competition=st.selectbox("Competition",["All competitions"]+competitions)
        if selected_competition!="All competitions":
            visible=[match for match in visible if str(match.get("competition") or "Competition unavailable")==selected_competition]
        if visible:
            for match in visible:
                with st.container(border=True):
                    top1,top2=st.columns([3,1])
                    with top1: st.caption(f"{match['competition']} · {match.get('country') or sport_label}")
                    with top2: st.markdown(f"**{match['status_text']}**")
                    home_col,score_col,away_col=st.columns([2,1,2],vertical_alignment="center")
                    with home_col:
                        if match.get("home_logo"): st.image(match["home_logo"],width=52)
                        st.markdown(f"**{match['home']}**")
                    with score_col:
                        st.markdown(f"<div style='text-align:center;font-size:1.25rem;font-weight:800'>{match['home_score']}<br><span style='color:#91a5ba;font-size:.8rem'>VS</span><br>{match['away_score']}</div>",unsafe_allow_html=True)
                    with away_col:
                        if match.get("away_logo"): st.image(match["away_logo"],width=52)
                        st.markdown(f"**{match['away']}**")
                    st.caption(f"Source match time: {match.get('time') or 'Not supplied'} · Retrieved: {match.get('retrieved_at')}")
                    st.link_button("Match details at SportScore",match["url"])
        else:
            st.info("No matches in this status group for the selected sport.")
        st.caption(f"Provider data updated: {matches[0].get('provider_updated_at') or 'not supplied'}")
        st.markdown('<a href="https://sportscore.com/" rel="dofollow" target="_blank" style="display:inline-flex;align-items:center;padding:7px 11px;background:#ffffff;color:#0a1e3d;border-radius:6px;text-decoration:none;font-weight:700">Powered by SportScore</a>',unsafe_allow_html=True)
        st.download_button("Download match data CSV",pd.DataFrame(matches).to_csv(index=False).encode(),"aio_sports_matches.csv","text/csv")
    else:
        st.warning("The sports provider did not return match data. Try again later or choose another sport.")
        st.markdown('[Open SportScore directly](https://sportscore.com/)')

elif page=="World Economy":
    header("ECONOMY / DEVELOPMENT INDICATORS","Long-run world indicators.","Explore annual World Bank statistics. These are historical series, not live market prices or intraday financial feeds.")
    countries={"World":"WLD","India":"IND","United States":"USA","China":"CHN","Japan":"JPN","Germany":"DEU","Brazil":"BRA","United Kingdom":"GBR"}
    indicators={"GDP (current US$)":"NY.GDP.MKTP.CD","GDP per capita (current US$)":"NY.GDP.PCAP.CD","Population, total":"SP.POP.TOTL","Inflation, consumer prices (annual %)":"FP.CPI.TOTL.ZG","Unemployment, total (%)":"SL.UEM.TOTL.ZS","CO₂ emissions (metric tons per capita)":"EN.ATM.CO2E.PC"}
    c1,c2=st.columns(2)
    with c1: country=st.selectbox("Economy",list(countries))
    with c2: indicator=st.selectbox("Indicator",list(indicators))
    series=get_world_bank_indicator(countries[country],indicators[indicator],full=True)
    if series:
        df=pd.DataFrame(series).sort_values("year")
        latest=df.dropna(subset=["value"]).tail(1)
        if not latest.empty: st.metric("Latest available value",f"{latest.iloc[0]['value']:,.2f}",str(int(latest.iloc[0]["year"])))
        st.line_chart(df.set_index("year")[["value"]])
        st.dataframe(df.sort_values("year",ascending=False),use_container_width=True,hide_index=True)
        st.download_button("Download indicator CSV",df.to_csv(index=False).encode(),f"world_bank_{indicators[indicator]}.csv","text/csv")
        st.caption("World Bank Indicators API · annual series · Latest reporting year varies by indicator.")
    else: st.info("No indicator values returned for this selection.")

elif page=="Global Search":
    header("DISCOVERY / STORED DATA","Search across AIO.","Find records saved by AIO collectors across news, sports, weather, earthquakes and economic datasets. This searches stored snapshots, not every live provider.")
    try:
        available_datasets=aio_storage.saved_dataset_names()
        with st.form("aio_global_search"):
            search_term=st.text_input("Search all saved data",placeholder="Try a country, city, team, headline or event")
            dataset_choice=st.selectbox("Dataset",["All datasets"]+available_datasets)
            result_limit=st.select_slider("Maximum results",options=[25,50,100,250,500],value=100)
            search_submitted=st.form_submit_button("Search saved records",type="primary")
        if search_submitted:
            if not search_term.strip():
                st.warning("Enter a search term.")
            else:
                found=aio_storage.search_saved_records(
                    search_term,
                    dataset_id=None if dataset_choice=="All datasets" else dataset_choice,
                    limit=result_limit,
                )
                if found:
                    st.success(f"{len(found)} matching record(s) found.")
                    flattened=[]
                    for record in found:
                        row={
                            "_dataset":record["dataset_id"],
                            "_source":record["source_name"],
                            "_collected_at_utc":record["collected_at_utc"],
                            "_source_url":record["source_url"],
                            **record["payload"],
                        }
                        flattened.append(row)
                    result_frame=pd.json_normalize(flattened)
                    st.dataframe(result_frame,use_container_width=True,hide_index=True)
                    st.download_button("Download search results CSV",result_frame.to_csv(index=False).encode("utf-8"),
                                       "aio_global_search.csv","text/csv")
                else:
                    st.info("No matching records were found in the saved snapshots. Collect datasets in Data Storage first.")
        if not available_datasets:
            st.info("No saved datasets yet. Open Data Storage and collect connected datasets to populate global search.")
    except Exception as exc:
        st.error(f"Global search could not read the local database: {type(exc).__name__}: {exc}")

elif page=="Data Storage":
    header("DATA PLATFORM / PERSISTENCE","Your data, retained.","Collect snapshots from connected public providers and store them in a local SQLite database with source attribution, collection timestamps and an ingestion history.")
    try:
        aio_storage.initialize_database()
        summary=aio_storage.storage_summary()
        db_path=aio_storage.database_path()
        m1,m2,m3=st.columns(3)
        with m1: st.metric("Stored records",f"{summary['records']:,}")
        with m2: st.metric("Collection runs",f"{summary['runs']:,}")
        with m3: st.metric("Datasets stored",f"{summary['datasets']:,}")
        st.caption(f"Storage engine: SQLite · Database file: {db_path}")
        st.info("The database is stored on the machine running AIO. Local runs retain data between sessions. Streamlit Cloud's local filesystem may be temporary; external PostgreSQL storage is a later scaling step.")
        st.markdown("#### Collect and save connected data")
        st.write("This action requests the current available data from each connected source and saves each dataset as a separate collection run. It can take a little time.")
        if st.button("Collect and save connected datasets",type="primary",use_container_width=True):
            results=[]
            def save_frame(dataset_id,source_name,value,source_url,data_kind):
                if isinstance(value,pd.DataFrame):
                    records=value.astype(object).where(pd.notna(value),None).to_dict("records")
                elif isinstance(value,dict):
                    records=[value]
                elif isinstance(value,list):
                    records=value
                else:
                    records=[]
                results.append(aio_storage.save_dataset(dataset_id,source_name,records,source_url,data_kind))
            with st.spinner("Collecting public data and writing database snapshots..."):
                for city in CITY_CATALOG:
                    weather=get_weather(city)
                    if weather:
                        save_frame(f"weather_{city.lower().replace(' ','_')}","Open-Meteo Forecast",weather,"https://open-meteo.com/","MODEL_CURRENT_AND_FORECAST")
                    air=get_air_quality(city)
                    if air:
                        air_record={"city":city,**air}
                        save_frame(f"air_quality_{city.lower().replace(' ','_')}","Open-Meteo Air Quality",air_record,"https://open-meteo.com/","MODEL_OUTPUT")
                earthquakes=get_earthquakes("day")
                save_frame("earthquakes_day","USGS ComCat",earthquakes,"https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php","OBSERVED_EVENT_CATALOGUE")
                disaster_alerts=get_disaster_alerts(30)
                save_frame("global_disaster_alerts","GDACS",disaster_alerts,"https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH","MULTI_HAZARD_ALERTS")
                headlines=get_news("world",30,"24h")
                save_frame("world_news","Google News RSS",headlines,"https://news.google.com/","HEADLINE_METADATA")
                for sport_name,sport_key in SPORTS.items():
                    matches=get_sports_matches(sport_key,30)
                    save_frame(f"sports_{sport_key}","SportScore",matches,"https://sportscore.com/","MATCH_SCORE_AND_FIXTURE")
                economy=get_world_bank_indicator("WLD","NY.GDP.MKTP.CD",full=True)
                save_frame("world_gdp_annual","World Bank",economy,"https://data.worldbank.org/indicator/NY.GDP.MKTP.CD","ANNUAL_HISTORICAL_INDICATOR")
            st.session_state["aio_last_storage_results"]=results
            st.success("Collection attempt finished. Review each provider's result below.")
        results=st.session_state.get("aio_last_storage_results",[])
        if results:
            st.markdown("#### Latest collection attempt")
            st.dataframe(pd.DataFrame(results),use_container_width=True,hide_index=True)
            saved=sum(item.get("records_saved",0) for item in results)
            failed=sum(item.get("run_status")=="FAILED" for item in results)
            st.caption(f"Records saved in this attempt: {saved:,} · Failed runs: {failed}")
        st.markdown("#### Data quality and freshness")
        quality_rows=aio_storage.data_quality_report(stale_after_hours=24)
        if quality_rows:
            quality_df=pd.DataFrame(quality_rows)
            quality_columns=["dataset_id","source_name","run_status","records_saved","age_hours","duplicate_keys","empty_payloads","missing_source_urls","quality_status","quality_notes"]
            st.dataframe(quality_df[quality_columns],use_container_width=True,hide_index=True)
            st.caption("Generic checks only: latest collection result, snapshot age (24-hour review threshold), duplicate keys within the latest run, empty payloads and missing source links. A dataset-specific schema is needed to validate domain-required fields.")
        else:
            st.info("No collection runs are available for quality checks yet.")
        st.markdown("#### Stored datasets")
        datasets=aio_storage.saved_dataset_names()
        if datasets:
            selected_dataset=st.selectbox("Choose a saved dataset",datasets)
            saved_rows=aio_storage.read_saved_records(selected_dataset,100)
            if saved_rows:
                payload_df=pd.json_normalize([row["payload"] for row in saved_rows])
                st.caption(f"Showing up to 100 most recently stored records for {selected_dataset}.")
                st.dataframe(payload_df,use_container_width=True,hide_index=True)
                st.download_button("Download saved dataset CSV",payload_df.to_csv(index=False).encode("utf-8"),f"{selected_dataset}.csv","text/csv")
        else:
            st.info("No datasets have been saved yet. Use the collection button to create the first snapshots.")
        st.markdown("#### Ingestion history")
        runs=aio_storage.recent_runs(50)
        if runs:
            st.dataframe(pd.DataFrame(runs),use_container_width=True,hide_index=True)
        else:
            st.caption("No ingestion runs recorded yet.")
    except Exception as exc:
        st.error(f"Storage initialization or query failed: {type(exc).__name__}: {exc}")
        st.caption("Check the project folder permissions and the configured AIO_DATABASE_PATH.")

elif page=="Sources & Status":
    header("PROVENANCE / OBSERVABILITY","Know where every signal comes from.","Provider registry and cache behaviour. This table describes integration configuration; it is not a claim of guaranteed provider uptime.")
    df=pd.DataFrame(source_registry(),columns=["Provider","Domain","Data type","Cache / refresh","Integration status"])
    st.dataframe(df,use_container_width=True,hide_index=True)
    st.markdown("#### Freshness and interpretation")
    st.write("AIO retrieval timestamps identify when the app fetched a response. Provider event times and publication/seen dates are preserved separately where supplied. Forecasts are model products; World Bank data are annual statistics. A cache duration does not guarantee source freshness.")
    st.markdown("#### Usage and licensing")
    st.write("Check provider terms, attribution requirements and rate limits before scaling. Open-Meteo's free API is intended for non-commercial use under its published terms; assess commercial access before commercial use. CARTO map tiles are hosted by the provider; review usage policy.")
    st.markdown("#### Integrity rules")
    st.write("- No simulated aircraft, ship or webcam feeds presented as live.")
    st.write("- Missing upstream results are displayed as unavailable.")
    st.write("- News pages link to original publishers.")
    st.write("- Public webcam integrations will be added only where embedding is explicitly permitted.")

elif page=="About AIO":
    header("PRODUCT / PROJECT BRIEF","ALL IN ONE.","The Entire World. One Platform.")
    st.markdown("### Product vision")
    st.write("A unified global information and intelligence platform that brings public information domains into one searchable, map-aware workspace.")
    st.markdown("### Working in release 0.2")
    st.write("- Unified command center and global event map")
    st.write("- Multi-city weather forecasts and air-quality model values")
    st.write("- Dedicated India dashboard with city conditions, national headlines, regional earthquakes, economic indicators and airport reference data")
    st.write("- USGS recent earthquake catalogue and GDACS multi-hazard disaster alerts")
    st.write("- Google News RSS headline search with publisher links and available thumbnails")
    st.write("- World Bank annual development indicators")
    st.write("- Sports scores and match listings for cricket, football, basketball and tennis via SportScore")
    st.write("- Local SQLite storage, collection history, saved dataset exports and cross-dataset search")
    st.write("- Regional live aircraft positions, selected-aircraft experimental tracks and previous-day airport activity history")
    st.write("- Optional OAG flight schedules, connections and aviation master-data lookups when API access is configured")
    st.write("- Source registry and CSV downloads")
    st.markdown("### Planned expansion")
    st.write("Live commercial airport boards with operational delay/status data, road traffic, maritime AIS and ports, rail running status, authorized public webcams, richer vector mapping, sports standings, AI search, retrieval-augmented generation, knowledge graphs and predictive analytics.")
    st.markdown("### Technology")
    st.write("Python · Streamlit · Pandas · Requests · PyDeck · REST APIs · GitHub")
    st.markdown("### Product principles")
    st.write("One coherent product, free-first infrastructure, verified public sources, transparent freshness and no claims of real-time coverage unless the source actually provides it.")
    st.markdown("[Open the ALL IN ONE GitHub repository](https://github.com/jeevanpj/ALL_IN_ONE)")

st.markdown("---")
st.caption("ALL IN ONE · The Entire World. One Platform. | Release 0.3 global intelligence workspace | Availability depends on upstream providers.")
