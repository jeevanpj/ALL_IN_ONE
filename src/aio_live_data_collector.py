#!/usr/bin/env python3
"""On-demand Open-Meteo and USGS collector. Run locally when required."""
from datetime import datetime, timezone
from pathlib import Path
import csv, json, logging, requests, pandas as pd

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/"data/raw"; OUT=ROOT/"data/processed"; LOG=ROOT/"logs"
CITIES={"Bengaluru":(12.9716,77.5946),"Delhi":(28.6139,77.2090),"Mumbai":(19.0760,72.8777),"London":(51.5072,-0.1276),"New York":(40.7128,-74.0060)}
HEADERS={"User-Agent":"ALL-IN-ONE-collector/0.1"}

def get_json(url,params=None):
    r=requests.get(url,params=params,headers=HEADERS,timeout=20); r.raise_for_status(); return r.json()

def main():
    for p in (RAW,OUT,LOG,ROOT/"data/manifests"): p.mkdir(parents=True,exist_ok=True)
    logging.basicConfig(filename=LOG/"aio_collector.log",level=logging.INFO)
    stamp=datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    weather=[]
    try:
        for city,(lat,lon) in CITIES.items():
            data=get_json("https://api.open-meteo.com/v1/forecast",{"latitude":lat,"longitude":lon,"current":"temperature_2m,relative_humidity_2m,wind_speed_10m","daily":"temperature_2m_max,temperature_2m_min,precipitation_probability_max","forecast_days":7,"timezone":"auto"})
            (RAW/f"weather_{city.lower()}_{stamp}.json").write_text(json.dumps(data,indent=2),encoding="utf-8")
            for i,day in enumerate(data.get("daily",{}).get("time",[])):
                d=data["daily"]; c=data.get("current",{})
                weather.append({"city":city,"latitude":lat,"longitude":lon,"forecast_date":day,"current_temperature":c.get("temperature_2m"),"humidity":c.get("relative_humidity_2m"),"wind_speed":c.get("wind_speed_10m"),"temperature_max":d["temperature_2m_max"][i],"temperature_min":d["temperature_2m_min"][i],"rain_probability_max":d["precipitation_probability_max"][i],"retrieved_at_utc":datetime.now(timezone.utc).isoformat()})
        pd.DataFrame(weather).to_csv(OUT/"weather_forecast.csv",index=False)
        logging.info("weather rows=%s",len(weather))
    except Exception:
        logging.exception("Weather collector failed"); raise
    try:
        data=get_json("https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson")
        (RAW/f"usgs_earthquakes_{stamp}.json").write_text(json.dumps(data,indent=2),encoding="utf-8")
        rows=[]
        for f in data.get("features",[]):
            p=f.get("properties") or {}; c=(f.get("geometry") or {}).get("coordinates") or [None,None,None]
            rows.append({"event_id":f.get("id"),"event_time_utc":datetime.fromtimestamp(p["time"]/1000,timezone.utc).isoformat() if p.get("time") else None,"magnitude":p.get("mag"),"place":p.get("place"),"longitude":c[0],"latitude":c[1],"depth_km":c[2],"event_url":p.get("url"),"retrieved_at_utc":datetime.now(timezone.utc).isoformat()})
        pd.DataFrame(rows).to_csv(OUT/"earthquake_events.csv",index=False)
        logging.info("earthquake rows=%s",len(rows))
    except Exception:
        logging.exception("Earthquake collector failed"); raise
    print("AIO collector completed. Inspect data/processed and data/raw.")

if __name__=="__main__": main()
