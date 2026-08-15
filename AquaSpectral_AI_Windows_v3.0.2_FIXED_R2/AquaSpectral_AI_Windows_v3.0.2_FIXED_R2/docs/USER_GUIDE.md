# AquaSpectral AI 3.0 User Guide

## Start

Double-click `START_AQUASPECTRAL_V3.bat` (or the backward-compatible `START_AQUASPECTRAL.bat`). The launcher starts the FastAPI backend on port **2003** and the GUI on **8501**.

## Directional coordinates

Enter latitude as a positive degree magnitude plus `N` or `S`. Enter longitude as a positive degree magnitude plus `E` or `W`. The GUI displays both signed decimal WGS84 coordinates and DMS notation such as `11° 06′ 30.60″ N`.

Altitude is shown in meters. The entered altitude is retained as metadata, and a separate internet elevation lookup is displayed when available.

## Live Monitor

Click **RUN LIVE SATELLITE ANALYSIS**. AquaSpectral then:

1. contacts the live Sentinel-2 data provider;
2. searches newest-to-oldest scenes within your look-back/cloud policy;
3. rejects unusable cloud/shadow/snow target pixels;
4. samples Sentinel-2 spectral bands;
5. validates water pixels;
6. calculates NDWI/MNDWI/NDTI/NDCI;
7. fetches current weather/elevation/industrial context;
8. generates recommendations, evidence and a report hash;
9. saves a history row.

## Locations

Select any ISO country. Use built-in presets when available, or click **Discover water bodies live** to query rivers, lakes, reservoirs and dams. Select a location and load it into Live Monitor.

## Quality & Industry

This tab separates:

- satellite-observable proxies such as turbidity/suspended sediment and chlorophyll/algal signal;
- nearby mapped industrial/wastewater context;
- parameters that still require laboratory testing.

## Evidence / Proof

Use this tab to show judges or auditors the actual satellite acquisition UTC, scene ID, provider query time, cloud cover, scene age, tested-scene count and report SHA-256. You can also refresh external provider health.

## Saved Data

Every successful analysis is appended to local history with save date/time, area, coordinates/directions, altitude/elevation, scene timestamp, scene ID and spectral quality indicators.

## API & Docs

The GUI shows the detected system IPv4 and the two LAN URLs. Swagger/OpenAPI is available at `http://<PC-IP>:2003/docs`.
