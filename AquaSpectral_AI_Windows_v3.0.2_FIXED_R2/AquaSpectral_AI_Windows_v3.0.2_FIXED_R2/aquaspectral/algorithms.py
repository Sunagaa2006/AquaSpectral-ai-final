from __future__ import annotations

from dataclasses import dataclass, asdict
from math import isfinite
from statistics import median
from typing import Iterable, Mapping, Sequence

EPS = 1e-12


@dataclass(frozen=True)
class SpectralIndices:
    ndwi: float | None
    mndwi: float | None
    ndti: float | None
    ndci: float | None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class QualityAssessment:
    grade: str
    risk_score: float
    turbidity_level: str
    chlorophyll_level: str
    water_confidence: float
    interpretation: str
    calibration_note: str

    def to_dict(self) -> dict:
        return asdict(self)


def _safe_ratio(num: float, den: float) -> float | None:
    if not (isfinite(num) and isfinite(den)) or abs(den) < EPS:
        return None
    value = num / den
    if not isfinite(value):
        return None
    return max(-1.0, min(1.0, float(value)))


def compute_indices(bands: Mapping[str, float]) -> SpectralIndices:
    """Compute AquaSpectral indices from Sentinel-2 reflectance-like band values.

    Ratios are scale invariant, so Sentinel-2 scaled integer reflectance values work
    as long as all participating bands use the same reflectance scaling.
    """
    green = float(bands["B03"])
    red = float(bands["B04"])
    rededge = float(bands["B05"])
    nir = float(bands["B08"])
    swir = float(bands.get("B11", 0.0))

    ndwi = _safe_ratio(green - nir, green + nir)
    ndti = _safe_ratio(red - green, red + green)
    ndci = _safe_ratio(rededge - red, rededge + red)
    mndwi = _safe_ratio(green - swir, green + swir) if swir > 0 else None
    return SpectralIndices(ndwi=ndwi, mndwi=mndwi, ndti=ndti, ndci=ndci)


def is_cloud_scl(scl: int | None) -> bool:
    # Sentinel-2 L2A Scene Classification Layer classes typically treated as unusable.
    return scl in {0, 1, 3, 8, 9, 10, 11}


def is_water_pixel(indices: SpectralIndices, scl: int | None = None) -> bool:
    if scl == 6:  # Water class in Sentinel-2 L2A SCL
        return True
    if is_cloud_scl(scl):
        return False
    ndwi_ok = indices.ndwi is not None and indices.ndwi > 0.05
    mndwi_ok = indices.mndwi is not None and indices.mndwi > 0.00
    return bool(ndwi_ok or mndwi_ok)


def _norm(value: float | None, low: float, high: float) -> float:
    if value is None:
        return 0.0
    if high <= low:
        return 0.0
    return max(0.0, min(1.0, (value - low) / (high - low)))


def classify_quality(indices: SpectralIndices, water_confidence: float) -> QualityAssessment:
    """Heuristic spectral risk classification.

    Important: this is NOT a laboratory regulatory classification. Thresholds are
    project heuristics inherited from the AquaSpectral concept and should be replaced
    by site-specific calibration for NTU, TSS or chlorophyll concentration reporting.
    """
    ndti = indices.ndti
    ndci = indices.ndci

    if ndti is None:
        turbidity_level = "Unknown"
    elif ndti < 0.05:
        turbidity_level = "Low"
    elif ndti < 0.15:
        turbidity_level = "Elevated"
    elif ndti < 0.35:
        turbidity_level = "High"
    else:
        turbidity_level = "Very High"

    if ndci is None:
        chlorophyll_level = "Unknown"
    elif ndci < 0.10:
        chlorophyll_level = "Low"
    elif ndci < 0.25:
        chlorophyll_level = "Elevated"
    elif ndci < 0.40:
        chlorophyll_level = "High"
    else:
        chlorophyll_level = "Very High"

    turb_risk = _norm(ndti, 0.00, 0.40)
    chl_risk = _norm(ndci, 0.00, 0.45)
    confidence_penalty = (1.0 - max(0.0, min(1.0, water_confidence))) * 0.15
    risk = 100.0 * min(1.0, 0.58 * turb_risk + 0.42 * chl_risk + confidence_penalty)

    if risk < 20:
        grade = "A"
    elif risk < 40:
        grade = "B"
    elif risk < 60:
        grade = "C"
    elif risk < 80:
        grade = "D"
    else:
        grade = "E"

    interpretation = {
        "A": "Low spectral anomaly at the sampled water pixels.",
        "B": "Mild spectral anomaly; field verification is recommended for decisions.",
        "C": "Moderate spectral anomaly; prioritize field sampling and trend review.",
        "D": "High spectral anomaly; investigate turbidity/algal causes with in-situ tests.",
        "E": "Very high spectral anomaly; urgent field verification is recommended.",
    }[grade]

    return QualityAssessment(
        grade=grade,
        risk_score=round(risk, 1),
        turbidity_level=turbidity_level,
        chlorophyll_level=chlorophyll_level,
        water_confidence=round(max(0.0, min(1.0, water_confidence)), 3),
        interpretation=interpretation,
        calibration_note=(
            "Spectral indices and risk grade are remote-sensing proxies. Absolute NTU, "
            "TSS mg/L, chlorophyll-a µg/L, pH, DO, BOD/COD, EC/TDS require calibrated "
            "field/laboratory measurements."
        ),
    )


def robust_median_bands(samples: Iterable[Mapping[str, float]]) -> dict[str, float]:
    samples = list(samples)
    if not samples:
        raise ValueError("No valid samples available")
    keys = sorted(set.intersection(*(set(s.keys()) for s in samples)))
    result: dict[str, float] = {}
    for key in keys:
        vals = [float(s[key]) for s in samples if isfinite(float(s[key]))]
        if vals:
            result[key] = float(median(vals))
    return result


def apply_linear_calibration(index_value: float | None, cfg: Mapping[str, object]) -> float | None:
    if index_value is None or not bool(cfg.get("enabled", False)):
        return None
    a = float(cfg.get("a", 1.0))
    b = float(cfg.get("b", 0.0))
    value = a * index_value + b
    return round(value, 3) if isfinite(value) else None
