# FastAPI Reference — Port 2003

Default bind: `0.0.0.0:2003`

Interactive Swagger/OpenAPI page:

`http://<PC-IP>:2003/docs`

## GET /

Basic service identity and server UTC time.

## GET /health

Returns:

- API server time
- primary satellite API status
- provider status/latency records for Planetary Computer, Copernicus STAC, Open-Meteo and OpenStreetMap Nominatim

## POST /v1/analyze

Example JSON body:

```json
{
  "latitude": 8.6753,
  "longitude": 77.8154,
  "altitude_m": 0,
  "lookback_days": 120,
  "max_cloud_pct": 40,
  "sample_radius_m": 30,
  "allow_nearby_water": true,
  "industrial_radius_m": 10000,
  "include_live_context": true,
  "save_history": true
}
```

Returns the complete evidence report, including satellite result, spectral indices, assessment, live context, recommendations, provenance and SHA-256 fingerprint.

## GET /v1/coordinates

Query parameters: `latitude`, `longitude`, `altitude_m`.

Returns signed decimal, DMS notation and hemisphere names.

## GET /v1/locations/countries

Returns all ISO countries known to the installed `pycountry` package.

## GET /v1/locations/presets?country=IN

Returns built-in AquaSpectral presets for the ISO alpha-2 country code.

## GET /v1/locations/discover?country=DE&limit=50

Runs a live Wikidata discovery query for rivers, lakes, reservoirs and dams.

## GET /v1/history?limit=100

Returns saved local monitoring history.
