# AquaSpectral AI 3.0 — Architecture

## 1. Runtime architecture

```text
Windows PC / LAN
│
├── Streamlit GUI :8501
│   ├── Live Monitor
│   ├── Locations
│   ├── Quality & Industry
│   ├── Evidence / Proof
│   ├── Saved Data
│   └── API & Docs
│
├── FastAPI Backend :2003
│   ├── /health
│   ├── /v1/analyze
│   ├── /v1/coordinates
│   ├── /v1/locations/*
│   └── /v1/history
│
└── AquaSpectral Core
    ├── satellite.py       Sentinel-2 STAC search + point band sampling
    ├── algorithms.py      NDWI/MNDWI/NDTI/NDCI + classification
    ├── live_context.py    current weather/elevation/industrial context
    ├── locations.py       ISO country list + presets + live discovery
    ├── geo_utils.py       N/S/E/W + DMS formatting
    ├── insights.py        proxy interpretation + actions
    └── reporting.py       evidence payload + history + SHA-256
```

## 2. External live sources

1. **Microsoft Planetary Computer** — primary Sentinel-2 Level-2A STAC search, point-band data and rendered scene layer.
2. **Copernicus Data Space Ecosystem STAC** — independent provider-health proof shown in the GUI.
3. **Open-Meteo** — current weather and terrain elevation context.
4. **OpenStreetMap / Overpass** — live mapped industrial, works and wastewater proximity context.
5. **Wikidata Query Service** — country-based live discovery of rivers, lakes, reservoirs and dams.

## 3. Analysis flow

1. User enters latitude magnitude + hemisphere and longitude magnitude + hemisphere.
2. Coordinates are converted to signed WGS84 decimal degrees and DMS strings.
3. Current UTC query time is recorded.
4. The latest Sentinel-2 L2A scenes inside the look-back window are requested from STAC.
5. Scenes are sorted newest-first.
6. Up to the configured scene trial limit is checked until the exact target pixel is usable (non-cloud/shadow/snow).
7. Bands B03, B04, B05, B08, B11 and SCL are retrieved.
8. A local 3×3 grid is sampled when a radius is enabled.
9. Water pixels are selected using SCL/NDWI/MNDWI logic.
10. Median usable-water band values are calculated.
11. NDWI, MNDWI, NDTI and NDCI are calculated.
12. Spectral screening grade/risk is computed.
13. Current weather, elevation and industrial context are fetched in parallel.
14. Recommendations and lab-confirmation targets are generated.
15. A provenance payload is built and SHA-256 fingerprinted.
16. The analysis is saved to local JSONL history.

## 4. Design principles

- **No fake live result:** if the satellite provider is unavailable, the dashboard reports the failure.
- **Acquisition time ≠ current time:** satellite acquisition and current API-fetch time are displayed separately.
- **Proxies ≠ chemistry:** satellite signals are not represented as direct pH/BOD/COD/metals/pathogen measurements.
- **Proximity ≠ causation:** nearby industrial map features are context only.
- **Field calibration:** absolute NTU or chlorophyll concentration is disabled unless calibration coefficients are explicitly supplied.
