import streamlit as st
import pandas as pd
import pydeck as pdk
from datetime import datetime, timezone
from src.aio_services import CITY_CATALOG, get_weather, get_earthquakes, get_news, get_world_bank_indicator, get_air_quality, source_registry, SPORTS, get_sports_matches, get_airports, get_disaster_alerts, get_road_route, get_nearby_rail_stations, get_railradar_station_directory, get_railradar_trains_between, get_railradar_live_train
from src.aio_aviation import REGIONS, get_live_aircraft, get_live_aircraft_track, get_airport_activity, search_route_flights, search_connections, search_master_data
from src import aio_storage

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
    header("GLOBAL MOBILITY / TRANSPORT INTELLIGENCE","Air traffic, as it moves.","Choose an airport for basic reference information, or select a live aircraft and follow its reported position.")
    transport_mode=st.radio("TRANSPORT MODE",["By Air","By Road","By Water","By Train"],horizontal=True,key="aio_transport_mode")
    st.markdown("---")
    if transport_mode=="By Air":
        st.markdown("### Aviation")
        air_tab=st.radio("AIR DATA",["Airports","Live flight tracker","Find flights","Connections","Master Data","Arrivals & departures"],horizontal=True,key="aio_air_tab")
        if air_tab=="Airports":
            airports=get_airports()
            if not airports.empty:
                airport_region=st.selectbox("Airport region",["Worldwide","India only"],key="aio_transport_airport_region")
                if airport_region=="India only":
                    airports=airports[airports["iso_country"].astype(str).str.upper()=="IN"].copy()
                airport_view=airports.rename(columns={"latitude_deg":"latitude","longitude_deg":"longitude"})
                airport_view["airport_label"]=airport_view.apply(
                    lambda r: f"{r.get('name','Airport')} · {r.get('iata_code') or '—'} / {r.get('icao_code') or '—'}", axis=1
                )
                map_points(airport_view,"latitude","longitude","{name}\nIATA: {iata_code} · ICAO: {icao_code}",[92,174,255,175],9000)
                st.dataframe(
                    airports[["name","iata_code","icao_code","iso_country"]].rename(
                        columns={"name":"Airport","iata_code":"IATA","icao_code":"ICAO","iso_country":"Country"}
                    ).head(200),
                    use_container_width=True,hide_index=True
                )
                st.caption(f"Airport reference data · OurAirports · Retrieved {airports.attrs.get('retrieved_at','timestamp unavailable')}. This is not an operational-status feed.")
            else:
                st.warning("Airport reference data is currently unavailable.")
        elif air_tab=="Live flight tracker":
            st.markdown("#### Live air traffic")
            st.caption("All aircraft currently reporting usable positions to OpenSky in the selected region. Coverage depends on receiver visibility; this is not every aircraft worldwide.")
            region=st.selectbox("Airspace region",list(REGIONS),index=0,key="aio_flight_region")
            refresh=st.button("Refresh live air traffic",key="aio_flight_refresh")
            if refresh:
                get_live_aircraft.clear()
            aircraft=get_live_aircraft(region)
            if aircraft.empty:
                st.warning(aircraft.attrs.get("error","No aircraft positions returned for this region."))
            else:
                # Keep a short in-session history so successive refreshes can draw movement trails.
                history_key=f"aio_air_history_{region}"
                history=st.session_state.get(history_key,[])
                snapshot=aircraft[["icao24","callsign","longitude","latitude","heading_deg","last_contact"]].copy()
                snapshot["captured_at"]=datetime.now(timezone.utc).isoformat(timespec="seconds")
                history.append(snapshot.to_dict("records"))
                history=history[-8:]
                st.session_state[history_key]=history

                current=aircraft.copy()
                current["plane_symbol"]="✈"
                m1,m2,m3=st.columns(3)
                with m1: st.metric("Aircraft visible",f"{len(current):,}")
                with m2: st.metric("Airspace",region)
                with m3: st.metric("Last retrieved",aircraft.attrs.get("retrieved_at","—"))
                st.caption("Plane markers show reported heading. Trail lines are built from positions captured during your refreshes in this browser session; they are not a full historical flight route.")

                # Build one short trail per aircraft from this session's successive snapshots.
                trails=[]
                for hex_id in current["icao24"].astype(str):
                    coords=[]
                    for old_snapshot in history:
                        for point in old_snapshot:
                            if str(point.get("icao24"))==hex_id and point.get("longitude") is not None and point.get("latitude") is not None:
                                coord=[point["longitude"],point["latitude"]]
                                if not coords or coord!=coords[-1]:
                                    coords.append(coord)
                    if len(coords)>1:
                        trails.append({"icao24":hex_id,"path":coords})
                layers=[]
                if trails:
                    layers.append(pdk.Layer(
                        "PathLayer",data=trails,get_path="path",
                        get_color=[255,174,92,175],get_width=2,width_min_pixels=2,
                        pickable=True,auto_highlight=True
                    ))
                layers.append(pdk.Layer(
                    "TextLayer",data=current,
                    get_position="[longitude, latitude]",get_text="plane_symbol",
                    get_size=18,get_angle="heading_deg",get_color=[102,230,178,255],
                    get_alignment_baseline="center",get_pixel_offset=[0,0],
                    size_min_pixels=12,size_max_pixels=22,pickable=True
                ))
                view=pdk.ViewState(
                    latitude=float(current["latitude"].mean()),
                    longitude=float(current["longitude"].mean()),zoom=3,pitch=0
                )
                st.pydeck_chart(pdk.Deck(
                    layers=layers,initial_view_state=view,
                    map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
                    tooltip={"text":"{callsign} · {icao24}\nAltitude: {baro_altitude_m} m"}
                ),use_container_width=True)

                flight_options={
                    f"{row.callsign} · {row.icao24}": row.icao24
                    for row in current.itertuples(index=False)
                }
                selected_label=st.selectbox("Select a plane to inspect",list(flight_options),key="aio_selected_flight")
                selected_icao=flight_options[selected_label]
                selected=current[current["icao24"]==selected_icao].iloc[0]
                m1,m2,m3,m4=st.columns(4)
                with m1: st.metric("Callsign",str(selected["callsign"]))
                with m2: st.metric("Altitude",f"{selected['baro_altitude_m']:.0f} m" if pd.notna(selected["baro_altitude_m"]) else "—")
                with m3: st.metric("Speed",f"{selected['velocity_ms']*3.6:.0f} km/h" if pd.notna(selected["velocity_ms"]) else "—")
                with m4: st.metric("Heading",f"{selected['heading_deg']:.0f}°" if pd.notna(selected["heading_deg"]) else "—")
                st.write(f"**Aircraft ID:** {selected_icao} · **Origin country:** {selected['origin_country']} · **Last contact:** {selected['last_contact_utc'] or 'Unavailable'}")
                st.write(f"**Current reported position:** {selected['latitude']:.5f}, {selected['longitude']:.5f}")
                st.markdown("#### Selected aircraft route")
                selected_track=get_live_aircraft_track(selected_icao)
                if selected_track:
                    track_frame=pd.DataFrame(selected_track).dropna(subset=["latitude","longitude"])
                    if len(track_frame)>1:
                        track_path=track_frame[["longitude","latitude"]].values.tolist()
                        track_layers=[
                            pdk.Layer("PathLayer",data=[{"path":track_path}],get_path="path",
                                      get_color=[255,174,92,220],get_width=3,width_min_pixels=3),
                            pdk.Layer("ScatterplotLayer",data=track_frame.tail(1),
                                      get_position="[longitude, latitude]",get_fill_color=[102,230,178,255],
                                      get_radius=2500,radius_min_pixels=6),
                        ]
                        track_view=pdk.ViewState(latitude=float(track_frame["latitude"].mean()),
                                                 longitude=float(track_frame["longitude"].mean()),zoom=4,pitch=0)
                        st.pydeck_chart(pdk.Deck(layers=track_layers,initial_view_state=track_view,
                                                 map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json"),
                                        use_container_width=True)
                        st.caption("OpenSky experimental trajectory for this aircraft. Track waypoints are sampled and may not show every position.")
                    else:
                        st.info("OpenSky returned fewer than two route points for this aircraft.")
                else:
                    st.info("No OpenSky trajectory is available for this aircraft right now. The map above still shows its current reported position.")
                st.markdown("#### Aircraft currently visible")
                visible=current[["callsign","icao24","baro_altitude_m","velocity_ms","heading_deg","last_contact_utc"]].copy()
                visible["velocity_ms"]=pd.to_numeric(visible["velocity_ms"],errors="coerce")*3.6
                visible=visible.rename(columns={
                    "callsign":"Callsign","icao24":"Aircraft ID","baro_altitude_m":"Altitude (m)",
                    "velocity_ms":"Speed (km/h)","heading_deg":"Heading (°)","last_contact_utc":"Last contact (UTC)"
                })
                st.dataframe(visible.head(250),use_container_width=True,hide_index=True)
                st.caption(f"Source: OpenSky Network · Retrieved {aircraft.attrs.get('retrieved_at')} · API credits and coverage limits apply.")
        elif air_tab=="Find flights":
            st.markdown("#### Find upcoming flights")
            st.write("Search scheduled services between two airports. Enter the three-letter IATA codes, for example BOM to BLR.")
            with st.form("aio_route_flight_search"):
                left,right=st.columns(2)
                with left:
                    origin_code=st.text_input("From airport (IATA)",value="BOM",max_chars=3).strip().upper()
                with right:
                    destination_code=st.text_input("To airport (IATA)",value="BLR",max_chars=3).strip().upper()
                travel_date=st.date_input("Departure date",value=datetime.now().date())
                route_submitted=st.form_submit_button("Search flights")
            if route_submitted:
                with st.spinner("Searching flight schedules..."):
                    route_result=search_route_flights(origin_code,destination_code,travel_date)
                if route_result.get("error"):
                    st.info(route_result["error"])
                    if route_result.get("setup_url"):
                        st.markdown(f"[Get a free OAG developer API key]({route_result['setup_url']})")
                flights=route_result.get("flights",[])
                if flights:
                    st.success(f"{len(flights)} scheduled flight result(s) returned.")
                    st.caption(f"{route_result.get('provider')} · Retrieved {route_result.get('retrieved_at')} · Free tier returns up to 10 results per call.")
                    flight_table=pd.json_normalize(flights,sep="_")
                    preferred=[col for col in flight_table.columns if any(term in col.lower() for term in [
                        "flight", "airline", "departure", "arrival", "airport", "status", "terminal", "gate", "duration"
                    ])]
                    st.dataframe(flight_table[preferred].head(10) if preferred else flight_table.head(10),use_container_width=True,hide_index=True)
                elif not route_result.get("error"):
                    st.info("No scheduled flights found for this route and date.")
            st.caption("Schedule/status coverage depends on the provider and route. A scheduled flight is not proof that it is currently airborne. Live aircraft positions are shown in the Live flight tracker.")
        elif air_tab=="Connections":
            st.markdown("#### Connecting flight search")
            st.caption("OAG's connection dataset is refreshed weekly. Results describe viable scheduled connections, not live availability or ticket prices.")
            with st.form("aio_connections_search"):
                c1,c2=st.columns(2)
                with c1: conn_origin=st.text_input("Origin airport (IATA)",value="BOM",max_chars=3).strip().upper()
                with c2: conn_destination=st.text_input("Destination airport (IATA)",value="LHR",max_chars=3).strip().upper()
                conn_date=st.date_input("Journey date",value=datetime.now().date(),key="aio_conn_date")
                conn_submit=st.form_submit_button("Find connections")
            if conn_submit:
                with st.spinner("Searching OAG connection data..."):
                    conn_result=search_connections(conn_origin,conn_destination,conn_date)
                if conn_result.get("error"):
                    st.warning(conn_result["error"])
                elif conn_result.get("data"):
                    st.success(f"{len(conn_result['data'])} connection record(s) returned.")
                    st.dataframe(pd.json_normalize(conn_result["data"],sep="_"),use_container_width=True,hide_index=True)
                    st.caption(f"OAG Flight Info Connections · Retrieved {conn_result.get('retrieved_at')} · Weekly dataset; free-tier limits apply.")
                else:
                    st.info("No connection records were returned for this search.")
        elif air_tab=="Master Data":
            st.markdown("#### Aviation reference directory")
            st.caption("Search OAG reference records for airport locations, airline carriers and aircraft equipment. Master Data free access is limited to one result per call.")
            with st.form("aio_master_data_search"):
                kind=st.selectbox("Reference type",["Airports","Airlines","Aircraft"])
                default_term={"Airports":"BOM","Airlines":"AI","Aircraft":"320"}[kind]
                term=st.text_input("Search code",value=default_term,help="Airport code, airline code, or aircraft type code.")
                code_options=["IATA","ICAO"] if kind=="Airlines" else ["IATA","ICAO","FAA"]
                code_type=st.selectbox("Code standard",code_options)
                master_submit=st.form_submit_button("Look up reference")
            if master_submit:
                with st.spinner("Looking up OAG master data..."):
                    master_result=search_master_data(kind,term,code_type)
                if master_result.get("error"):
                    st.warning(master_result["error"])
                elif master_result.get("data"):
                    st.success("Master Data record returned.")
                    st.dataframe(pd.json_normalize(master_result["data"],sep="_"),use_container_width=True,hide_index=True)
                    st.caption(f"OAG Master Data · Retrieved {master_result.get('retrieved_at')} · One result per free-tier call.")
                else:
                    st.info("No matching reference record was returned.")
        else:
            st.markdown("#### Airport arrivals and departures")
            st.caption("OpenSky provides previous-day airport flight records through a nightly batch. This is historical activity, not a live operational board; gate, delay and current landed status are not supplied.")
            with st.form("aio_airport_activity_search"):
                airport_icao=st.text_input("Airport ICAO code",value="VOBL",max_chars=4,
                                           help="Examples: VOBL Bengaluru · VABB Mumbai · VIDP Delhi").strip().upper()
                activity_direction=st.radio("Flight activity",["Arrivals","Departures"],horizontal=True)
                activity_submit=st.form_submit_button("Load airport activity")
            if activity_submit:
                with st.spinner("Loading previous-day airport records from OpenSky..."):
                    activity=get_airport_activity(airport_icao,"arrival" if activity_direction=="Arrivals" else "departure")
                if activity.get("error"):
                    st.warning(activity["error"])
                elif activity.get("flights"):
                    st.success(f"{len(activity['flights'])} {activity_direction.lower()} record(s) returned for {airport_icao}.")
                    st.caption(f"UTC window: {activity['window_start_utc']} to {activity['window_end_utc']} · Retrieved {activity['retrieved_at']}")
                    activity_df=pd.DataFrame(activity["flights"])
                    display_cols=["callsign","icao24","departure_airport","arrival_airport","first_seen_utc","last_seen_utc"]
                    st.dataframe(activity_df[display_cols],use_container_width=True,hide_index=True)
                    flight_labels=[
                        f"{row['callsign']} · {row['icao24'] or 'unknown aircraft'}"
                        for row in activity["flights"]
                    ]
                    selected_activity_label=st.selectbox("Inspect a flight path",flight_labels,key="aio_airport_activity_selected")
                    selected_activity=activity["flights"][flight_labels.index(selected_activity_label)]
                    track_timestamp=selected_activity.get("first_seen_epoch") or selected_activity.get("last_seen_epoch") or 0
                    historical_track=get_live_aircraft_track(selected_activity.get("icao24"),track_timestamp)
                    if historical_track:
                        track_frame=pd.DataFrame(historical_track).dropna(subset=["latitude","longitude"])
                        if len(track_frame)>1:
                            track_path=track_frame[["longitude","latitude"]].values.tolist()
                            track_layer=pdk.Layer("PathLayer",data=[{"path":track_path}],get_path="path",
                                                  get_color=[255,174,92,220],get_width=3,width_min_pixels=3)
                            track_view=pdk.ViewState(latitude=float(track_frame["latitude"].mean()),
                                                     longitude=float(track_frame["longitude"].mean()),zoom=4,pitch=0)
                            st.pydeck_chart(pdk.Deck(layers=[track_layer],initial_view_state=track_view,
                                                     map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json"),
                                            use_container_width=True)
                        else:
                            st.info("A route line is unavailable for this flight.")
                    else:
                        st.info("OpenSky has no trajectory available for the selected historical flight.")
                    st.download_button("Download airport activity CSV",activity_df.to_csv(index=False).encode("utf-8"),
                                       f"{airport_icao}_{activity_direction.lower()}_history.csv","text/csv")
                else:
                    st.info("OpenSky returned no records for the previous UTC day.")
            st.caption("A true live arrivals/departures board still requires a commercial operational-status feed. OpenSky airport records are updated in a nightly batch.")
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
        st.markdown("### Maritime intelligence")
        st.info("Ports and vessel tracking are not connected yet. Live vessel positions require a permitted AIS data source.")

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
                from_col, swap_col, to_col = st.columns([1, 0.22, 1], vertical_alignment="bottom")
                with from_col:
                    from_label = st.selectbox("FROM STATION", station_labels, index=0,
                                               key="aio_rail_from_station",
                                               help="Type a station name or code to filter the list.")
                with swap_col:
                    st.markdown("<div style='height:30px'></div>", unsafe_allow_html=True)
                    swap_rail = st.button("↔", key="aio_rail_swap", help="Swap origin and destination")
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
            if swap_rail:
                old_from = st.session_state.get("aio_rail_from_station")
                old_to = st.session_state.get("aio_rail_to_station")
                if old_from and old_to:
                    st.session_state["aio_rail_from_station"] = old_to
                    st.session_state["aio_rail_to_station"] = old_from
                    st.rerun()
            if rail_search:
                origin_station = station_lookup[from_label]
                destination_station = station_lookup[to_label]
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
                        track_now = st.button("Load live train status", key="aio_rail_track", use_container_width=True)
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
