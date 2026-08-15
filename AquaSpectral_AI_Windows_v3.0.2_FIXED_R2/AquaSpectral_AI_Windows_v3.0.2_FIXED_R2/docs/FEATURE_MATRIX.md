# Feature Matrix

| Feature | v3.0 status | Evidence/implementation |
|---|---|---|
| Live internet Sentinel-2 search | Implemented | `aquaspectral/satellite.py` |
| Actual acquisition timestamp | Implemented | Scene metadata + Evidence tab |
| Latest catalogue timestamp | Implemented | `latest_catalog_scene_utc` |
| Scene age | Implemented | computed from UTC acquisition |
| Cloud rejection | Implemented | SCL + scene trial loop |
| N/S latitude | Implemented | `geo_utils.py` |
| E/W longitude | Implemented | `geo_utils.py` |
| DMS notation | Implemented | coordinate display |
| Altitude in meters | Implemented | manual metadata + live elevation |
| All-country selector | Implemented | `pycountry` |
| Country water presets | Implemented | curated database |
| Live river/lake/dam discovery | Implemented | Wikidata SPARQL |
| Current weather | Implemented | Open-Meteo |
| Industrial proximity | Implemented | OSM Overpass |
| Impurity proxy panel | Implemented | NDTI/NDCI + scientific scope |
| Improvement recommendations | Implemented | deterministic decision rules |
| Saved date/area/scene | Implemented | JSONL history |
| API port 2003 | Implemented | FastAPI/Uvicorn |
| LAN GUI/API | Implemented | bind `0.0.0.0` + detected IPv4 |
| One-click install and run BAT | Implemented | `START_AQUASPECTRAL_V3.bat` |
| Swagger docs | Implemented | FastAPI `/docs` |
| Tamper-evident evidence hash | Implemented | SHA-256 |
| pH/BOD/COD/metals from Sentinel-2 | Intentionally not fabricated | requires field/lab data |
