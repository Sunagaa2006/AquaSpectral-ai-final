# Source Repository Upgrade Notes

Reference repository:

`https://github.com/Sunagaa2006/aquaspectral-ai`

At the time this package was prepared, the repository root contained `README.md`, `app.py` and `requirements.txt`. The original Streamlit application already provided the AquaSpectral visual concept, preset river coordinates, NDWI/NDTI-related messaging, Folium mapping, anomaly cards and an advection/dispersion demonstration.

## Main technical change in this Windows package

The original custom-coordinate path allowed the user to manually adjust spectral indices. This package changes the live workflow so water indices are obtained from Sentinel-2 Level-2A data retrieved over the internet for the entered coordinates.

## What was intentionally not treated as automatic truth

The original demo included manually configured river flow velocity/dispersion and plume forecasts. This package does not silently invent those values for arbitrary coordinates. A physically meaningful plume forecast needs flow direction, velocity and dispersion information from a hydrodynamic model or field/operational source.

Likewise, remote-sensing anomaly thresholds are retained only as a labeled screening heuristic rather than being presented as legal compliance measurements.

## Upgrade summary

- Custom/global coordinates.
- Altitude metadata.
- Live Sentinel-2 L2A STAC search.
- Scene cloud filtering and target-pixel screening.
- SCL-aware water/cloud logic.
- 3x3 local sampling option.
- Median spectral aggregation.
- NDWI, MNDWI, NDTI, NDCI.
- Explicit exact-point versus nearby-water semantics.
- Satellite acquisition metadata.
- Sentinel scene map overlay when available.
- Calibration framework with absolute outputs disabled by default.
- JSON report + SHA-256 fingerprint.
- Local history + CSV export.
- Windows one-click environment/bootstrap BAT files.
- Unit tests and troubleshooting documentation.
