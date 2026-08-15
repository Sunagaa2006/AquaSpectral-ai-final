from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any


def build_report_payload(
    analysis: dict[str, Any],
    indices: dict[str, Any],
    assessment: dict[str, Any],
    calibrated: dict[str, Any],
    *,
    coordinate_display: dict[str, Any] | None = None,
    live_context: dict[str, Any] | None = None,
    impurity_proxies: list[dict[str, Any]] | None = None,
    recommendations: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    generated = datetime.now(timezone.utc).isoformat()
    scene = analysis.get('scene', {})
    payload = {
        'generated_utc': generated,
        'system': 'AquaSpectral AI 3.0.2',
        'data_source': 'Live Sentinel-2 L2A via Microsoft Planetary Computer STAC/Data APIs',
        'analysis': analysis,
        'coordinate_display': coordinate_display or {},
        'indices': indices,
        'assessment': assessment,
        'calibrated_estimates': calibrated,
        'impurity_proxies': impurity_proxies or [],
        'recommendations': recommendations or [],
        'live_context': live_context or {},
        'provenance': {
            'report_generated_utc': generated,
            'satellite_provider': scene.get('source_provider') or analysis.get('source_provider'),
            'satellite_collection': scene.get('collection'),
            'satellite_item_id': scene.get('item_id'),
            'satellite_acquired_utc': scene.get('acquired_utc'),
            'satellite_query_checked_utc': scene.get('queried_utc'),
            'latest_catalog_scene_utc': analysis.get('latest_catalog_scene_utc'),
            'scene_age_hours': scene.get('scene_age_hours'),
            'search_started_utc': analysis.get('search_started_utc'),
            'search_completed_utc': analysis.get('search_completed_utc'),
            'tested_scene_count': analysis.get('tested_scene_count'),
        },
        'scientific_scope': (
            'Remote-sensing screening result. Sentinel-2 spectral indices can support optical turbidity/suspended-sediment '
            'and chlorophyll/algal screening, but they are not direct measurements of pH, DO, BOD/COD, EC/TDS, pathogens, '
            'heavy metals or regulatory compliance. Absolute concentrations require site-specific calibration and/or field/lab measurements.'
        ),
    }
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    payload['sha256'] = hashlib.sha256(canonical.encode('utf-8')).hexdigest()
    return payload


def report_json_bytes(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, ensure_ascii=False, indent=2).encode('utf-8')


def append_history(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    analysis = payload.get('analysis', {})
    scene = analysis.get('scene', {})
    coord = payload.get('coordinate_display', {})
    live = payload.get('live_context', {})
    elev = live.get('elevation', {}) if isinstance(live, dict) else {}
    entry = {
        'saved_utc': payload.get('generated_utc'),
        'area': analysis.get('place_name'),
        'latitude': analysis.get('target_lat'),
        'latitude_dms': coord.get('latitude_dms'),
        'longitude': analysis.get('target_lon'),
        'longitude_dms': coord.get('longitude_dms'),
        'altitude_m': analysis.get('altitude_m'),
        'live_elevation_m': elev.get('elevation_m') if isinstance(elev, dict) else None,
        'scene_id': scene.get('item_id'),
        'satellite_acquired_utc': scene.get('acquired_utc'),
        'scene_age_hours': scene.get('scene_age_hours'),
        'cloud_cover_pct': scene.get('cloud_cover_pct'),
        'ndwi': payload.get('indices', {}).get('ndwi'),
        'ndti': payload.get('indices', {}).get('ndti'),
        'ndci': payload.get('indices', {}).get('ndci'),
        'grade': payload.get('assessment', {}).get('grade'),
        'risk_score': payload.get('assessment', {}).get('risk_score'),
        'sha256': payload.get('sha256'),
    }
    with path.open('a', encoding='utf-8') as f:
        f.write(json.dumps(entry, ensure_ascii=False) + '\n')


def load_history(path: Path, limit: int = 100) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding='utf-8').splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows[-limit:][::-1]
