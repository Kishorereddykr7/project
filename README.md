# Weather Data Pipeline Project

## Overview

This project was built as part of a coding interview exercise.
It demonstrates a simple data engineering pipeline in Python with the following steps:
	1.	Load and explore a provided dataset (weather.data).
	2.	Normalize the data into an SQLite database with station, date_dim, and weather_fact tables.
	3.	Add geocoding (latitude/longitude) for stations using the Geopy Nominatim API (sampled to avoid rate limits).
	4.	Implement a simple prediction query for bounding boxes of coordinates (returns average weather statistics).
	5.	Provide a minimal visualization of the aggregated results.

## Setup 

- Ensure you have Python 3.10+ installed.
- Install dependencies using uv:
```bash
uv venv
uv pip install pandas geopy matplotlib
```

-Run the main.py and normalize_and_geo.py
```bash
python main.py
python normalize_and_geo.py
```

