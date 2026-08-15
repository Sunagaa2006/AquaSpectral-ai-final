# AquaSpectral AI 3.0.2 — Global Water Intelligence Platform

AquaSpectral AI is a Windows-first, hackathon-ready water-monitoring platform that combines **live Sentinel-2 Level-2A satellite retrieval**, spectral water screening, current internet context, industrial-proximity intelligence, global location discovery, a professional Streamlit dashboard, and a FastAPI backend on **port 2003**.

## What changed in v3.0

- Directional coordinates: latitude as **N/S**, longitude as **E/W**, plus DMS notation and signed decimal equivalents.
- Altitude/elevation displayed in **meters**, with optional live terrain elevation lookup.
- Live satellite proof: provider, collection, scene ID, actual acquisition UTC, latest catalogue timestamp, scene age, cloud cover, API query time, tested scenes, and SHA-256 report fingerprint.
- Global **Locations** tab with every ISO country, built-in high-value presets, and live Wikidata discovery for rivers, lakes, reservoirs and dams.
- Current weather context: temperature, cloud, rain, humidity, pressure, wind, and API observation timestamp.
- Industrial/wastewater proximity context from live OpenStreetMap/Overpass queries.
- Water-quality proxy panel for suspended sediment/turbidity and chlorophyll/algal activity.
- Deterministic action recommendations with scientific safeguards and recommended confirmatory field/lab tests.
- Saved monitoring history includes date/time, area, directional coordinates, altitude/elevation, satellite timestamp, scene ID, spectral indicators, grade and report hash.
- FastAPI backend with Swagger documentation on `http://<PC-IP>:2003/docs`.
- One-click Windows installer/launcher plus install-only, run-only, stop, check, reset and firewall BAT files.

## Live vs “real-time”

The application performs a **live internet query at analysis time**. An orbiting satellite does not create a new image every second. Therefore the water-quality imagery is the **newest real Sentinel-2 acquisition available for that coordinate**, and the dashboard displays the acquisition time and age explicitly. Current weather and other context are fetched separately at the current internet query time.

## Start

Double-click `START_AQUASPECTRAL_V3.bat`.

The launcher starts:

- GUI: `http://127.0.0.1:8501`
- API: `http://127.0.0.1:2003/docs`
- LAN GUI: `http://<detected-PC-IP>:8501`
- LAN API: `http://<detected-PC-IP>:2003/docs`

## Core algorithms

- NDWI = `(Green - NIR) / (Green + NIR)`
- MNDWI = `(Green - SWIR) / (Green + SWIR)`
- NDTI = `(Red - Green) / (Red + Green)`
- NDCI = `(RedEdge - Red) / (RedEdge + Red)`
- Sentinel-2 Scene Classification Layer (SCL) rejects cloud/shadow/snow classes.
- A 3×3 local sample grid plus robust median aggregation reduces single-pixel noise.
- A heuristic spectral risk score combines turbidity and chlorophyll signals with water-pixel confidence.

See `docs/` for architecture, algorithms, evidence, deployment, API, data schema, limitations and a judge demo script.
