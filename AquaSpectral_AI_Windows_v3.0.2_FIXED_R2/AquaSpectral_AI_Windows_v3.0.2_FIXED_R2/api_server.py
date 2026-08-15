from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import json

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from aquaspectral.algorithms import apply_linear_calibration, classify_quality, compute_indices
from aquaspectral.geo_utils import coordinate_display
from aquaspectral.insights import impurity_proxies, recommendations
from aquaspectral.live_context import live_context, provider_health
from aquaspectral.locations import countries, curated_locations, discover_water_bodies
from aquaspectral.reporting import append_history, build_report_payload, load_history
from aquaspectral.satellite import SatelliteError, analyze_location, api_health

ROOT = Path(__file__).resolve().parent
CALIBRATION_PATH = ROOT / 'config' / 'calibration.json'
HISTORY_PATH = ROOT / 'data' / 'analysis_history.jsonl'

app = FastAPI(
    title='AquaSpectral AI API',
    version='3.0.2',
    description=(
        'Live Sentinel-2 water-quality screening API. Satellite spectral indicators are screening proxies, '
        'not laboratory/regulatory measurements.'
    ),
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=False,
    allow_methods=['*'],
    allow_headers=['*'],
)


class AnalyzeRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    altitude_m: float = 0.0
    lookback_days: int = Field(120, ge=7, le=730)
    max_cloud_pct: int = Field(40, ge=1, le=100)
    sample_radius_m: int = Field(30, ge=0, le=250)
    allow_nearby_water: bool = True
    industrial_radius_m: int = Field(10000, ge=1000, le=25000)
    include_live_context: bool = True
    save_history: bool = True


def _calibration() -> dict[str, Any]:
    try:
        return json.loads(CALIBRATION_PATH.read_text(encoding='utf-8'))
    except Exception:
        return {}


def _build_complete(req: AnalyzeRequest) -> dict[str, Any]:
    result = analyze_location(
        lat=req.latitude,
        lon=req.longitude,
        altitude_m=req.altitude_m,
        lookback_days=req.lookback_days,
        max_cloud_pct=req.max_cloud_pct,
        sample_radius_m=req.sample_radius_m,
        allow_nearby_water=req.allow_nearby_water,
    )
    if not result.aggregate_bands:
        raise SatelliteError('No usable water pixels were available for spectral quality screening.')

    idx = compute_indices(result.aggregate_bands)
    assessment = classify_quality(idx, result.water_confidence)
    cfg = _calibration()
    calibrated = {
        'turbidity_ntu': apply_linear_calibration(idx.ndti, cfg.get('turbidity_ntu', {})),
        'chlorophyll_a_ug_l': apply_linear_calibration(idx.ndci, cfg.get('chlorophyll_a', {})),
    }
    context = live_context(req.latitude, req.longitude, req.industrial_radius_m) if req.include_live_context else {}
    coord = coordinate_display(req.latitude, req.longitude, req.altitude_m).to_dict()
    proxy_rows = impurity_proxies(idx.to_dict(), assessment.to_dict())
    rec_rows = recommendations(
        assessment.to_dict(),
        context.get('industrial_context') if context else None,
        context.get('weather') if context else None,
    )
    payload = build_report_payload(
        result.to_dict(), idx.to_dict(), assessment.to_dict(), calibrated,
        coordinate_display=coord, live_context=context,
        impurity_proxies=proxy_rows, recommendations=rec_rows,
    )
    if req.save_history:
        append_history(HISTORY_PATH, payload)
    return payload


@app.get('/')
def root() -> dict[str, Any]:
    return {
        'service': 'AquaSpectral AI API',
        'version': '3.0.2',
        'status': 'ready',
        'server_time_utc': datetime.now(timezone.utc).isoformat(),
        'docs': '/docs',
        'health': '/health',
    }


@app.get('/health')
def health() -> dict[str, Any]:
    satellite_ok, satellite_msg = api_health()
    return {
        'status': 'ok' if satellite_ok else 'degraded',
        'server_time_utc': datetime.now(timezone.utc).isoformat(),
        'satellite_api_online': satellite_ok,
        'satellite_api_message': satellite_msg,
        'providers': provider_health(),
    }


@app.post('/v1/analyze')
def analyze(req: AnalyzeRequest) -> dict[str, Any]:
    try:
        return _build_complete(req)
    except (SatelliteError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f'Live analysis failed: {exc}') from exc


@app.get('/v1/coordinates')
def coordinates(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    altitude_m: float = 0.0,
) -> dict[str, Any]:
    return coordinate_display(latitude, longitude, altitude_m).to_dict()


@app.get('/v1/locations/countries')
def country_list() -> list[dict[str, str]]:
    return countries()


@app.get('/v1/locations/presets')
def presets(country: str = Query(..., min_length=2, max_length=2)) -> dict[str, Any]:
    rows = curated_locations(country)
    return {'country': country.upper(), 'count': len(rows), 'locations': rows}


@app.get('/v1/locations/discover')
def discover(country: str = Query(..., min_length=2, max_length=2), limit: int = Query(60, ge=1, le=120)) -> dict[str, Any]:
    return discover_water_bodies(country, limit=limit)


@app.get('/v1/history')
def history(limit: int = Query(100, ge=1, le=1000)) -> list[dict[str, Any]]:
    return load_history(HISTORY_PATH, limit=limit)
