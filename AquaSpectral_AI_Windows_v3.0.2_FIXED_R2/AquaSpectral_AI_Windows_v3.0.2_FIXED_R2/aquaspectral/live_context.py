from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import math
import time
from typing import Any
from concurrent.futures import ThreadPoolExecutor

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

USER_AGENT = 'AquaSpectral-AI/3.0.2 (remote-sensing dashboard)'
OPEN_METEO_FORECAST = 'https://api.open-meteo.com/v1/forecast'
OPEN_METEO_ELEVATION = 'https://api.open-meteo.com/v1/elevation'
OVERPASS_ENDPOINTS = (
    'https://overpass-api.de/api/interpreter',
    'https://overpass.kumi.systems/api/interpreter',
)
COPERNICUS_STAC = 'https://stac.dataspace.copernicus.eu/v1'
PLANETARY_STAC = 'https://planetarycomputer.microsoft.com/api/stac/v1'


def _session() -> requests.Session:
    retry = Retry(
        total=2, connect=2, read=2, backoff_factor=0.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({'GET', 'POST'}), raise_on_status=False,
    )
    s = requests.Session()
    s.headers.update({'User-Agent': USER_AGENT, 'Accept': 'application/json'})
    adapter = HTTPAdapter(max_retries=retry)
    s.mount('https://', adapter)
    s.mount('http://', adapter)
    return s


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _health(url: str, label: str, timeout: float = 6.0) -> dict[str, Any]:
    started = time.perf_counter()
    checked = utc_now()
    try:
        r = _session().get(url, timeout=timeout)
        latency_ms = int((time.perf_counter() - started) * 1000)
        return {
            'name': label,
            'online': bool(r.ok),
            'http_status': r.status_code,
            'latency_ms': latency_ms,
            'checked_utc': checked,
            'endpoint': url,
            'message': 'online' if r.ok else f'HTTP {r.status_code}',
        }
    except requests.RequestException as exc:
        latency_ms = int((time.perf_counter() - started) * 1000)
        return {
            'name': label,
            'online': False,
            'http_status': None,
            'latency_ms': latency_ms,
            'checked_utc': checked,
            'endpoint': url,
            'message': str(exc),
        }


def provider_health() -> list[dict[str, Any]]:
    return [
        _health(PLANETARY_STAC + '/', 'Microsoft Planetary Computer STAC'),
        _health(COPERNICUS_STAC + '/', 'Copernicus Data Space STAC'),
        _health('https://api.open-meteo.com/v1/forecast?latitude=0&longitude=0&current=temperature_2m', 'Open-Meteo live context'),
        _health('https://nominatim.openstreetmap.org/status.php?format=json', 'OpenStreetMap Nominatim'),
    ]


def fetch_current_weather(lat: float, lon: float, timeout: float = 10.0) -> dict[str, Any]:
    params = {
        'latitude': float(lat),
        'longitude': float(lon),
        'current': ','.join([
            'temperature_2m', 'relative_humidity_2m', 'precipitation', 'rain',
            'weather_code', 'cloud_cover', 'surface_pressure',
            'wind_speed_10m', 'wind_direction_10m',
        ]),
        'timezone': 'UTC',
    }
    checked = utc_now()
    try:
        r = _session().get(OPEN_METEO_FORECAST, params=params, timeout=timeout)
        r.raise_for_status()
        d = r.json()
        current = d.get('current') or {}
        return {
            'available': True,
            'checked_utc': checked,
            'observation_time_utc': current.get('time'),
            'temperature_c': current.get('temperature_2m'),
            'relative_humidity_pct': current.get('relative_humidity_2m'),
            'precipitation_mm': current.get('precipitation'),
            'rain_mm': current.get('rain'),
            'cloud_cover_pct': current.get('cloud_cover'),
            'surface_pressure_hpa': current.get('surface_pressure'),
            'wind_speed_kmh': current.get('wind_speed_10m'),
            'wind_direction_deg': current.get('wind_direction_10m'),
            'weather_code': current.get('weather_code'),
            'source': 'Open-Meteo Forecast API',
        }
    except Exception as exc:
        return {'available': False, 'checked_utc': checked, 'error': str(exc), 'source': 'Open-Meteo Forecast API'}


def fetch_elevation(lat: float, lon: float, timeout: float = 10.0) -> dict[str, Any]:
    checked = utc_now()
    try:
        r = _session().get(OPEN_METEO_ELEVATION, params={'latitude': float(lat), 'longitude': float(lon)}, timeout=timeout)
        r.raise_for_status()
        d = r.json()
        elevations = d.get('elevation') or []
        value = float(elevations[0]) if elevations else None
        return {'available': value is not None, 'elevation_m': value, 'checked_utc': checked, 'source': 'Open-Meteo Elevation API'}
    except Exception as exc:
        return {'available': False, 'checked_utc': checked, 'error': str(exc), 'source': 'Open-Meteo Elevation API'}


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp/2)**2 + math.cos(p1) * math.cos(p2) * math.sin(dl/2)**2
    return 2 * r * math.asin(min(1, math.sqrt(a)))


def fetch_industrial_context(lat: float, lon: float, radius_m: int = 10000, timeout: float = 18.0) -> dict[str, Any]:
    """Live OpenStreetMap proximity context with mirror fallback; not an emissions measurement."""
    radius_m = max(1000, min(int(radius_m), 25000))
    query = f'''[out:json][timeout:15];(
      nwr["landuse"="industrial"](around:{radius_m},{lat},{lon});
      nwr["industrial"](around:{radius_m},{lat},{lon});
      nwr["man_made"="wastewater_plant"](around:{radius_m},{lat},{lon});
      nwr["man_made"="works"](around:{radius_m},{lat},{lon});
      nwr["amenity"="waste_transfer_station"](around:{radius_m},{lat},{lon});
    );out center tags 80;'''
    checked = utc_now()
    errors: list[str] = []
    for endpoint in OVERPASS_ENDPOINTS:
        try:
            r = _session().post(endpoint, data={'data': query}, timeout=timeout)
            if not r.ok:
                errors.append(f'{endpoint}: HTTP {r.status_code}')
                continue
            elements = r.json().get('elements', [])
            rows: list[dict[str, Any]] = []
            for e in elements:
                tags = e.get('tags') or {}
                elat = e.get('lat')
                elon = e.get('lon')
                if elat is None or elon is None:
                    center = e.get('center') or {}
                    elat, elon = center.get('lat'), center.get('lon')
                if elat is None or elon is None:
                    continue
                rows.append({
                    'name': tags.get('name') or tags.get('operator') or tags.get('industrial') or tags.get('landuse') or tags.get('man_made') or 'Mapped industrial feature',
                    'category': tags.get('industrial') or tags.get('man_made') or tags.get('landuse') or tags.get('amenity') or 'industrial',
                    'lat': float(elat),
                    'lon': float(elon),
                    'distance_km': round(_haversine_m(lat, lon, float(elat), float(elon)) / 1000.0, 2),
                    'operator': tags.get('operator'),
                    'website': tags.get('website'),
                })
            seen = set()
            dedup = []
            for row in sorted(rows, key=lambda x: x['distance_km']):
                key = (row['name'], row['category'], round(row['distance_km'], 1))
                if key in seen:
                    continue
                seen.add(key)
                dedup.append(row)
            return {
                'available': True,
                'checked_utc': checked,
                'radius_m': radius_m,
                'feature_count': len(dedup),
                'features': dedup[:25],
                'source': 'OpenStreetMap / Overpass API',
                'provider_endpoint': endpoint,
                'scope_note': 'Mapped proximity context for prioritization; nearby features can be reviewed alongside the spectral result.',
            }
        except Exception as exc:
            errors.append(f'{endpoint}: {exc}')

    return {
        'available': False, 'checked_utc': checked, 'radius_m': radius_m,
        'error': 'All OpenStreetMap/Overpass providers were unavailable. ' + ' | '.join(errors[-2:]),
        'features': [], 'feature_count': 0,
        'source': 'OpenStreetMap / Overpass API',
        'scope_note': 'Live industrial context can be retried when the provider is reachable.',
    }


def live_context(lat: float, lon: float, industrial_radius_m: int = 10000) -> dict[str, Any]:
    fetched = utc_now()
    # Independent internet APIs are fetched concurrently to reduce dashboard wait time.
    with ThreadPoolExecutor(max_workers=3) as pool:
        f_weather = pool.submit(fetch_current_weather, lat, lon)
        f_elevation = pool.submit(fetch_elevation, lat, lon)
        f_industry = pool.submit(fetch_industrial_context, lat, lon, industrial_radius_m)
        return {
            'fetched_utc': fetched,
            'weather': f_weather.result(),
            'elevation': f_elevation.result(),
            'industrial_context': f_industry.result(),
        }
