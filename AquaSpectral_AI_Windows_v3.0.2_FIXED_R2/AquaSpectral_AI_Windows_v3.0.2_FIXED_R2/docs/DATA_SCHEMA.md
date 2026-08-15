# Data and Evidence Schema

## Full JSON report

A report contains these top-level sections:

- `generated_utc`
- `system`
- `data_source`
- `analysis`
- `coordinate_display`
- `indices`
- `assessment`
- `calibrated_estimates`
- `impurity_proxies`
- `recommendations`
- `live_context`
- `provenance`
- `scientific_scope`
- `sha256`

## Saved history row

Each successful analysis appends one JSON line to `data/analysis_history.jsonl` with:

- save date/time UTC
- area / reverse-geocoded place
- decimal latitude/longitude
- DMS latitude/longitude with N/S/E/W
- entered altitude metadata
- live terrain elevation when available
- scene ID
- satellite acquisition UTC
- scene age
- scene cloud cover
- NDWI/NDTI/NDCI
- AquaSpectral grade
- spectral risk score
- SHA-256 report fingerprint

## Report hash

A canonical JSON representation is SHA-256 hashed before the `sha256` field itself is added. This creates a tamper-evident fingerprint for the evidence payload.
