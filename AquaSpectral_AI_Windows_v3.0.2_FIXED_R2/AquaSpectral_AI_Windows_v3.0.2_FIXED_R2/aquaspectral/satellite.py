from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
import math
import time
from typing import Any, Iterable
from urllib.parse import urlencode

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from concurrent.futures import ThreadPoolExecutor, as_completed

from .algorithms import compute_indices, is_cloud_scl, is_water_pixel, robust_median_bands

STAC_ROOT = "https://planetarycomputer.microsoft.com/api/stac/v1"
DATA_ROOT = "https://planetarycomputer.microsoft.com/api/data/v1"
SAS_ROOT = "https://planetarycomputer.microsoft.com/api/sas/v1/token"
COLLECTION = "sentinel-2-l2a"
DEFAULT_ASSETS = ("B03", "B04", "B05", "B08", "B11", "SCL")
USER_AGENT = "AquaSpectral-AI/3.0.2 (live satellite water-quality client)"


class SatelliteError(RuntimeError):
    pass


@dataclass
class SceneInfo:
    item_id: str
    acquired_utc: str
    cloud_cover_pct: float | None
    platform: str | None
    mgrs_tile: str | None
    self_href: str | None
    source_provider: str = "Microsoft Planetary Computer"
    collection: str = COLLECTION
    queried_utc: str | None = None
    scene_age_hours: float | None = None
    tile_url: str | None = None
    preview_url: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class PixelSample:
    lat: float
    lon: float
    distance_m: float
    bands: dict[str, float]
    scl: int | None
    indices: dict[str, float | None]
    is_water: bool
    is_cloud: bool

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class SatelliteAnalysis:
    scene: SceneInfo
    target_lat: float
    target_lon: float
    altitude_m: float
    place_name: str
    samples: list[PixelSample]
    center_is_water: bool
    used_nearby_water: bool
    water_sample_count: int
    valid_sample_count: int
    water_confidence: float
    aggregate_bands: dict[str, float]
    nearest_water_distance_m: float | None
    notes: list[str]
    source_provider: str = "Microsoft Planetary Computer / Sentinel-2 L2A"
    latest_catalog_scene_utc: str | None = None
    search_started_utc: str | None = None
    search_completed_utc: str | None = None
    tested_scene_count: int = 0
    requested_sample_radius_m: int = 0
    effective_sample_radius_m: int = 0

    def to_dict(self) -> dict:
        d = asdict(self)
        return d


def _session() -> requests.Session:
    retry = Retry(
        total=2, connect=2, read=2, backoff_factor=0.45,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({'GET', 'POST'}), raise_on_status=False,
    )
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
    adapter = HTTPAdapter(max_retries=retry)
    s.mount('https://', adapter)
    s.mount('http://', adapter)
    return s


def api_health(timeout: float = 8.0) -> tuple[bool, str]:
    try:
        r = _session().get(STAC_ROOT + "/", timeout=timeout)
        if r.ok:
            return True, "Planetary Computer STAC online"
        return False, f"STAC returned HTTP {r.status_code}"
    except requests.RequestException as exc:
        return False, f"Internet/STAC unavailable: {exc}"


def _iso_date(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).date().isoformat()


def _iso_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def search_scenes(
    lat: float,
    lon: float,
    lookback_days: int = 120,
    max_cloud_pct: int = 40,
    limit: int = 40,
    timeout: float = 25.0,
) -> list[dict[str, Any]]:
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=int(lookback_days))
    payload = {
        "collections": [COLLECTION],
        "intersects": {"type": "Point", "coordinates": [float(lon), float(lat)]},
        "datetime": f"{_iso_utc(start)}/{_iso_utc(end)}",
        "query": {"eo:cloud_cover": {"lt": float(max_cloud_pct)}},
        "limit": int(limit),
    }
    try:
        r = _session().post(f"{STAC_ROOT}/search", json=payload, timeout=timeout)
        r.raise_for_status()
        features = r.json().get("features", [])
    except (requests.RequestException, ValueError) as exc:
        raise SatelliteError(f"Sentinel-2 STAC search failed: {exc}") from exc

    def scene_dt(item: dict[str, Any]) -> str:
        return str(item.get("properties", {}).get("datetime") or "")

    # Prefer recent imagery; point-level cloud rejection is performed later.
    features.sort(key=scene_dt, reverse=True)
    return features


def _flatten_number(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, (list, tuple)):
        for v in value:
            x = _flatten_number(v)
            if x is not None:
                return x
    return None


def parse_point_response(payload: dict[str, Any], requested_assets: Iterable[str]) -> dict[str, float]:
    """Parse several TiTiler point response shapes across versions.

    This deliberately supports both older `values` structures and newer `assets`
    structures because point endpoint schemas have changed between TiTiler versions.
    """
    requested = list(requested_assets)
    out: dict[str, float] = {}

    # Newer multi-asset form: {assets: [{name, values, band_names}, ...]}
    if isinstance(payload.get("assets"), list):
        for asset in payload["assets"]:
            if not isinstance(asset, dict):
                continue
            name = str(asset.get("name") or "")
            value = _flatten_number(asset.get("values"))
            if name and value is not None:
                out[name] = value
        if out:
            return out

    values = payload.get("values")
    band_names = payload.get("band_names") or payload.get("bands")

    # Simple form: {values:[v1,v2], band_names:[B03,B04]}
    if isinstance(values, list) and isinstance(band_names, list) and len(values) == len(band_names):
        for name, value in zip(band_names, values):
            x = _flatten_number(value)
            if x is not None:
                clean = str(name).split("_")[0]
                out[clean] = x
        if out:
            return out

    # Older multi-asset tuples serialized to JSON: [[asset,[value],[band_name]], ...]
    if isinstance(values, list):
        for entry in values:
            if isinstance(entry, (list, tuple)) and len(entry) >= 2 and isinstance(entry[0], str):
                x = _flatten_number(entry[1])
                if x is not None:
                    out[entry[0]] = x
        if out:
            return out

    # Last-resort positional mapping.
    if isinstance(values, list) and len(values) == len(requested):
        for name, value in zip(requested, values):
            x = _flatten_number(value)
            if x is not None:
                out[name] = x
    return out


def _request_collection_item_point(
    item: dict[str, Any], lat: float, lon: float, assets: Iterable[str], timeout: float
) -> dict[str, float]:
    """TiTiler/STACApi-style item point route used by newer deployments."""
    item_id = item["id"]
    params: list[tuple[str, str]] = [("assets", a) for a in assets]
    url = f"{DATA_ROOT}/collections/{COLLECTION}/items/{item_id}/point/{lon:.8f},{lat:.8f}"
    r = _session().get(url, params=params, timeout=timeout)
    r.raise_for_status()
    parsed = parse_point_response(r.json(), assets)
    if parsed:
        return parsed
    raise SatelliteError("Collection/item point endpoint returned an unrecognized/empty payload")


def _request_item_point(
    item: dict[str, Any], lat: float, lon: float, assets: Iterable[str], timeout: float
) -> dict[str, float]:
    item_id = item["id"]
    params: list[tuple[str, str]] = [("collection", COLLECTION), ("item", item_id)]
    params += [("assets", a) for a in assets]
    url = f"{DATA_ROOT}/item/point/{lon:.8f},{lat:.8f}"
    r = _session().get(url, params=params, timeout=timeout)
    r.raise_for_status()
    parsed = parse_point_response(r.json(), assets)
    if parsed:
        return parsed
    raise SatelliteError("Point endpoint returned an unrecognized/empty payload")


def _request_stac_point(
    item: dict[str, Any], lat: float, lon: float, assets: Iterable[str], timeout: float
) -> dict[str, float]:
    # Defensive fallback for TiTiler installations exposing the generic STAC route.
    self_href = None
    for link in item.get("links", []):
        if link.get("rel") == "self":
            self_href = link.get("href")
            break
    if not self_href:
        self_href = f"{STAC_ROOT}/collections/{COLLECTION}/items/{item['id']}"
    params: list[tuple[str, str]] = [("url", self_href)] + [("assets", a) for a in assets]
    url = f"{DATA_ROOT}/stac/point/{lon:.8f},{lat:.8f}"
    r = _session().get(url, params=params, timeout=timeout)
    r.raise_for_status()
    parsed = parse_point_response(r.json(), assets)
    if parsed:
        return parsed
    raise SatelliteError("Fallback STAC point endpoint returned no usable values")


def _sign_asset_href(href: str, timeout: float) -> str:
    r = _session().get(f"{SAS_ROOT}/{COLLECTION}", timeout=timeout)
    r.raise_for_status()
    token = r.json().get("token")
    if not token:
        raise SatelliteError("Planetary Computer SAS token response contained no token")
    joiner = "&" if "?" in href else "?"
    return href + joiner + str(token)


def _request_cog_points(
    item: dict[str, Any], lat: float, lon: float, assets: Iterable[str], timeout: float
) -> dict[str, float]:
    out: dict[str, float] = {}
    item_assets = item.get("assets", {})
    for asset in assets:
        meta = item_assets.get(asset)
        if not isinstance(meta, dict) or not meta.get("href"):
            continue
        signed = _sign_asset_href(str(meta["href"]), timeout=timeout)
        url = f"{DATA_ROOT}/cog/point/{lon:.8f},{lat:.8f}"
        r = _session().get(url, params={"url": signed}, timeout=timeout)
        r.raise_for_status()
        p = r.json()
        value = _flatten_number(p.get("values"))
        if value is not None:
            out[asset] = value
    if not out:
        raise SatelliteError("COG point fallback returned no values")
    return out


def point_values(
    item: dict[str, Any], lat: float, lon: float, assets: Iterable[str] = DEFAULT_ASSETS, timeout: float = 25.0
) -> dict[str, float]:
    errors: list[str] = []
    for fn in (_request_collection_item_point, _request_item_point, _request_stac_point, _request_cog_points):
        try:
            return fn(item, lat, lon, assets, timeout)
        except Exception as exc:  # intentionally aggregates network/version fallbacks
            errors.append(f"{fn.__name__}: {exc}")
    raise SatelliteError("All satellite point readers failed. " + " | ".join(errors))


def _offset_coord(lat: float, lon: float, east_m: float, north_m: float) -> tuple[float, float]:
    dlat = north_m / 111_320.0
    coslat = max(0.01, math.cos(math.radians(lat)))
    dlon = east_m / (111_320.0 * coslat)
    return lat + dlat, lon + dlon


def _distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    # Haversine, sufficient for the small local sampling grid.
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def _scene_info(item: dict[str, Any]) -> SceneInfo:
    props = item.get("properties", {})
    self_href = None
    for link in item.get("links", []):
        if link.get("rel") == "self":
            self_href = link.get("href")
            break
    preview = None
    for key in ("rendered_preview", "thumbnail"):
        if isinstance(item.get("assets", {}).get(key), dict):
            preview = item["assets"][key].get("href")
            if preview:
                break
    acquired = str(props.get("datetime") or props.get("start_datetime") or "unknown")
    age_hours = None
    try:
        parsed = datetime.fromisoformat(acquired.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        age_hours = round(max(0.0, (datetime.now(timezone.utc) - parsed.astimezone(timezone.utc)).total_seconds() / 3600.0), 2)
    except Exception:
        pass
    return SceneInfo(
        item_id=str(item.get("id", "unknown")),
        acquired_utc=acquired,
        cloud_cover_pct=(float(props["eo:cloud_cover"]) if props.get("eo:cloud_cover") is not None else None),
        platform=props.get("platform"),
        mgrs_tile=props.get("s2:mgrs_tile"),
        self_href=self_href,
        source_provider="Microsoft Planetary Computer",
        collection=COLLECTION,
        queried_utc=datetime.now(timezone.utc).isoformat(),
        scene_age_hours=age_hours,
        preview_url=preview,
    )


def tile_url_for_item(item: dict[str, Any], timeout: float = 15.0) -> str | None:
    """Return a browser tile URL for the selected scene using several provider route shapes."""
    tile_asset = item.get("assets", {}).get("tilejson")
    candidates: list[tuple[str, dict[str, Any] | None]] = []
    if isinstance(tile_asset, dict) and tile_asset.get("href"):
        candidates.append((str(tile_asset["href"]), None))

    item_id = item.get('id')
    # Newer collection/item route first, then the older item route.
    candidates.extend([
        (
            f"{DATA_ROOT}/collections/{COLLECTION}/items/{item_id}/tilejson.json",
            {"assets": "visual", "asset_bidx": "visual|1,2,3", "nodata": "0", "format": "png"},
        ),
        (
            f"{DATA_ROOT}/item/tilejson.json",
            {"collection": COLLECTION, "item": item_id, "assets": "visual", "asset_bidx": "visual|1,2,3", "nodata": "0", "format": "png"},
        ),
    ])

    sess = _session()
    for url, params in candidates:
        try:
            r = sess.get(url, params=params, timeout=timeout)
            if not r.ok:
                continue
            tiles = r.json().get("tiles", [])
            if tiles:
                return str(tiles[0])
        except Exception:
            continue

    # Final COG fallback for deployments where only the generic COG renderer is available.
    visual = item.get('assets', {}).get('visual')
    if isinstance(visual, dict) and visual.get('href'):
        try:
            signed = _sign_asset_href(str(visual['href']), timeout=timeout)
            r = sess.get(f"{DATA_ROOT}/cog/tilejson.json", params={'url': signed}, timeout=timeout)
            if r.ok:
                tiles = r.json().get('tiles', [])
                if tiles:
                    return str(tiles[0])
        except Exception:
            pass
    return None


def reverse_geocode(lat: float, lon: float, timeout: float = 8.0) -> str:
    url = "https://nominatim.openstreetmap.org/reverse"
    params = {"format": "jsonv2", "lat": lat, "lon": lon, "zoom": 14, "addressdetails": 1}
    try:
        r = _session().get(url, params=params, timeout=timeout)
        if r.ok:
            data = r.json()
            return str(data.get("display_name") or f"{lat:.6f}, {lon:.6f}")
    except Exception:
        pass
    return f"{lat:.6f}, {lon:.6f}"


def _build_sample(lat: float, lon: float, target_lat: float, target_lon: float, values: dict[str, float]) -> PixelSample:
    scl = int(round(values["SCL"])) if "SCL" in values and values["SCL"] is not None else None
    bands = {k: float(v) for k, v in values.items() if k.startswith("B") and v is not None}
    required = {"B03", "B04", "B05", "B08"}
    if not required.issubset(bands):
        missing = sorted(required - set(bands))
        raise SatelliteError(f"Missing Sentinel-2 bands at point: {', '.join(missing)}")
    indices_obj = compute_indices(bands)
    cloud = is_cloud_scl(scl)
    water = is_water_pixel(indices_obj, scl)
    return PixelSample(
        lat=lat,
        lon=lon,
        distance_m=round(_distance_m(target_lat, target_lon, lat, lon), 2),
        bands=bands,
        scl=scl,
        indices=indices_obj.to_dict(),
        is_water=water,
        is_cloud=cloud,
    )


def _ring_positions(lat: float, lon: float, radius_m: int) -> list[tuple[float, float]]:
    """Center + eight evenly useful square-ring samples at the requested radius."""
    r = max(0, int(radius_m))
    if r <= 0:
        return [(lat, lon)]
    offsets = [
        (-r, -r), (0, -r), (r, -r),
        (-r, 0),            (r, 0),
        (-r, r),  (0, r),  (r, r),
    ]
    return [(lat, lon)] + [_offset_coord(lat, lon, east, north) for east, north in offsets]


def _unique_positions(groups: list[list[tuple[float, float]]]) -> list[tuple[float, float]]:
    out: list[tuple[float, float]] = []
    seen: set[tuple[int, int]] = set()
    for group in groups:
        for slat, slon in group:
            key = (round(slat * 10_000_000), round(slon * 10_000_000))
            if key in seen:
                continue
            seen.add(key)
            out.append((slat, slon))
    return out


def _sample_scene_points(
    item: dict[str, Any], target_lat: float, target_lon: float, positions: list[tuple[float, float]], max_workers: int = 4
) -> list[PixelSample]:
    """Read a small group of point samples concurrently while preserving deterministic order."""
    if not positions:
        return []

    def read_one(index_pos: tuple[int, tuple[float, float]]):
        i, (slat, slon) = index_pos
        vals = point_values(item, slat, slon)
        return i, _build_sample(slat, slon, target_lat, target_lon, vals)

    results: dict[int, PixelSample] = {}
    workers = max(1, min(int(max_workers), len(positions)))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(read_one, pair) for pair in enumerate(positions)]
        for fut in as_completed(futures):
            try:
                i, sample = fut.result()
                results[i] = sample
            except Exception:
                continue
    return [results[i] for i in sorted(results)]


def analyze_location(
    lat: float,
    lon: float,
    altitude_m: float = 0.0,
    lookback_days: int = 120,
    max_cloud_pct: int = 40,
    sample_radius_m: int = 30,
    allow_nearby_water: bool = True,
    max_scene_trials: int = 8,
) -> SatelliteAnalysis:
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Latitude/longitude are outside valid WGS84 ranges")

    search_started_utc = datetime.now(timezone.utc).isoformat()
    scenes = search_scenes(lat, lon, lookback_days, max_cloud_pct)
    latest_catalog_scene_utc = None
    if scenes:
        latest_catalog_scene_utc = str(
            scenes[0].get("properties", {}).get("datetime")
            or scenes[0].get("properties", {}).get("start_datetime")
            or ""
        ) or None
    if not scenes:
        raise SatelliteError("No Sentinel-2 L2A scenes found for the selected search window/cloud limit")

    requested_radius = max(0, int(sample_radius_m))
    # Smart shoreline recovery remains local and transparent. It is only used when nearby-water mode is enabled.
    search_radii = [requested_radius]
    if allow_nearby_water and requested_radius > 0:
        for candidate in (60, 120, 180):
            if candidate > requested_radius and candidate not in search_radii:
                search_radii.append(candidate)

    chosen: dict[str, Any] | None = None
    chosen_samples: list[PixelSample] = []
    selected_water: list[PixelSample] = []
    chosen_effective_radius = requested_radius
    scene_errors: list[str] = []
    tested_scene_count = 0
    expanded_trials = 0

    # Newest-first. A scene is accepted only when it yields an actual usable water sample,
    # rather than merely because the exact center pixel is non-cloudy.
    for item in scenes[:max_scene_trials]:
        tested_scene_count += 1
        item_id = str(item.get('id', 'scene'))
        try:
            primary_positions = _ring_positions(lat, lon, requested_radius)
            samples = _sample_scene_points(item, lat, lon, primary_positions)
            valid = [x for x in samples if not x.is_cloud]
            water = [x for x in valid if x.is_water]

            if water:
                chosen = item
                chosen_samples = samples
                selected_water = water
                chosen_effective_radius = requested_radius
                break

            # If the exact coordinate is slightly on a bank or a provider geocode is approximate,
            # search a few wider rings. To avoid slow calls, expand only on the first two scenes
            # that returned at least one valid sample.
            if allow_nearby_water and requested_radius > 0 and valid and expanded_trials < 2:
                expanded_trials += 1
                groups = [primary_positions]
                for radius in search_radii[1:]:
                    groups.append(_ring_positions(lat, lon, radius))
                    positions = _unique_positions(groups)
                    samples = _sample_scene_points(item, lat, lon, positions)
                    valid = [x for x in samples if not x.is_cloud]
                    water = [x for x in valid if x.is_water]
                    if water:
                        chosen = item
                        chosen_samples = samples
                        selected_water = water
                        chosen_effective_radius = radius
                        break
                if chosen is not None:
                    break

            if not samples:
                scene_errors.append(f'{item_id}: point reader returned no usable samples')
            elif not valid:
                scene_errors.append(f'{item_id}: sampled area was cloud/shadow/snow')
            else:
                scene_errors.append(f'{item_id}: no water-classified sample within {search_radii[-1]} m smart search')
        except Exception as exc:
            scene_errors.append(f'{item_id}: {exc}')

    if chosen is None or not selected_water:
        detail = ' | '.join(scene_errors[-4:])
        raise SatelliteError(
            f"Sentinel-2 scenes were found, but no usable water pixel was detected near this target "
            f"(searched up to {search_radii[-1]} m). Choose a listed water-body location, increase the sampling radius, "
            f"or retry with a wider look-back/cloud limit. Details: {detail}"
        )

    # Ensure the exact center sample is first when it was successfully read.
    chosen_samples.sort(key=lambda x: (x.distance_m > 0.5, x.distance_m))
    valid = [s for s in chosen_samples if not s.is_cloud]
    water = [s for s in valid if s.is_water]
    center_candidates = [s for s in chosen_samples if s.distance_m <= 0.5]
    center = center_candidates[0] if center_candidates else None
    center_is_water = bool(center and center.is_water and not center.is_cloud)

    used_nearby = not center_is_water
    notes: list[str] = []
    if center_is_water:
        notes.append("Exact coordinate is classified as a usable water pixel.")
    else:
        nearest_tmp = min((s.distance_m for s in water), default=None)
        notes.append(
            "Smart shoreline recovery used nearby water pixels"
            + (f"; nearest usable water sample was {nearest_tmp:.1f} m from the requested coordinate." if nearest_tmp is not None else ".")
        )
    if chosen_effective_radius > requested_radius:
        notes.append(
            f"Water search automatically expanded from ±{requested_radius} m to ±{chosen_effective_radius} m to avoid false shoreline failures."
        )

    aggregate = robust_median_bands([s.bands for s in water])
    nearest = min((s.distance_m for s in water), default=None)
    water_conf = (len(water) / len(valid)) if valid else 0.0
    if center_is_water:
        water_conf = max(water_conf, 0.65)
    elif water:
        water_conf = max(water_conf, 0.35)

    info = _scene_info(chosen)
    info.tile_url = tile_url_for_item(chosen)
    place = reverse_geocode(lat, lon)

    return SatelliteAnalysis(
        scene=info,
        target_lat=float(lat),
        target_lon=float(lon),
        altitude_m=float(altitude_m),
        place_name=place,
        samples=chosen_samples,
        center_is_water=center_is_water,
        used_nearby_water=used_nearby,
        water_sample_count=len(water),
        valid_sample_count=len(valid),
        water_confidence=round(water_conf, 3),
        aggregate_bands=aggregate,
        nearest_water_distance_m=nearest,
        notes=notes,
        source_provider="Microsoft Planetary Computer / Sentinel-2 L2A",
        latest_catalog_scene_utc=latest_catalog_scene_utc,
        search_started_utc=search_started_utc,
        search_completed_utc=datetime.now(timezone.utc).isoformat(),
        tested_scene_count=tested_scene_count,
        requested_sample_radius_m=requested_radius,
        effective_sample_radius_m=chosen_effective_radius,
    )

