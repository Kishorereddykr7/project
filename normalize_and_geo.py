import argparse
import pandas as pd
from geopy.geocoders import Nominatim
import time
from geopy.exc import GeocoderTimedOut
import pickle
import sqlite3

DB= "weather.db"
DATA = "weather.data"

recs = pickle.load(open(DATA, "rb"))
rows = []
for r in recs:
    d, s, x = r["Date"], r["Station"], r["Data"]
    t, w = x["Temperature"], x["Wind"]
    rows.append({
        "date": pd.to_datetime(d["Full"]),
        "year": d["Year"], "month": d["Month"], "week": d["Week of"],
        "station_code": s["Code"], "station_city": s["City"], "station_state": s["State"],
        "precip": x["Precipitation"], "temp_avg": t["Avg Temp"],
        "temp_max": t["Max Temp"], "temp_min": t["Min Temp"],
        "wind_dir": w["Direction"], "wind_spd": w["Speed"]
    })
df = pd.DataFrame(rows)


con = sqlite3.connect(DB); cur = con.cursor()
cur.executescript("DROP TABLE IF EXISTS station; DROP TABLE IF EXISTS date_dim; DROP TABLE IF EXISTS weather_fact;")
stations = df[["station_code","station_city","station_state"]].drop_duplicates().reset_index(drop=True)
stations["station_id"] = stations.index+1
dates = df[["date","year","month","week"]].drop_duplicates().reset_index(drop=True)
dates["date_id"] = dates.index+1
fact = df.merge(stations).merge(dates)
fact = fact[["station_id","date_id","precip","temp_avg","temp_max","temp_min","wind_dir","wind_spd"]]
stations.to_sql("station",con,index=False); dates.to_sql("date_dim",con,index=False); fact.to_sql("weather_fact",con,index=False)
cur.execute("ALTER TABLE station ADD COLUMN lat REAL;"); cur.execute("ALTER TABLE station ADD COLUMN lon REAL;")

geo = Nominatim(user_agent="demo")

def safe_geocode(q, retries=3):
    for _ in range(retries):
        try:
            return geo.geocode(q, timeout=10)
        except GeocoderTimedOut:
            time.sleep(1)  
    return None

for _, r in stations[stations.station_state=="Alabama"].iterrows():
    loc = safe_geocode(f"{r.station_city}, {r.station_state}")
    if loc:
        cur.execute("UPDATE station SET lat=?, lon=? WHERE station_code=?",
                    (loc.latitude, loc.longitude, r.station_code))
        con.commit()

def predict_bbox(x1,y1,x2,y2,days=5):
    q = """SELECT d.month,f.temp_avg,f.temp_max,f.temp_min,f.precip
           FROM weather_fact f
           JOIN station s ON f.station_id=s.station_id
           JOIN date_dim d ON f.date_id=d.date_id
           WHERE s.lat BETWEEN ? AND ? AND s.lon BETWEEN ? AND ?"""
    dfp = pd.read_sql(q,con,params=(min(y1,y2),max(y1,y2),min(x1,x2),max(x1,x2)))
    print(dfp.groupby("month").mean().round(2))

predict_bbox(-88,30,-84,36,5)
con.close()

