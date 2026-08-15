from __future__ import annotations

from typing import Any


def impurity_proxies(indices: dict[str, Any], assessment: dict[str, Any]) -> list[dict[str, str]]:
    ndti = indices.get('ndti')
    ndci = indices.get('ndci')
    ndwi = indices.get('ndwi')
    mndwi = indices.get('mndwi')
    rows = []

    def signal(value, low, mid, high):
        if value is None:
            return 'Unknown'
        if value < low:
            return 'Low'
        if value < mid:
            return 'Moderate'
        if value < high:
            return 'High'
        return 'Very High'

    rows.append({
        'indicator': 'Suspended sediment / turbidity signal',
        'signal': assessment.get('turbidity_level', signal(ndti, 0.05, 0.15, 0.35)),
        'evidence': f'NDTI = {ndti:.3f}' if isinstance(ndti, (int, float)) else 'NDTI unavailable',
        'meaning': 'Red-green spectral response used to screen for suspended sediment and turbid-water conditions.',
        'measurement_status': 'Sentinel-2 spectral indicator',
    })
    rows.append({
        'indicator': 'Chlorophyll / algal activity signal',
        'signal': assessment.get('chlorophyll_level', signal(ndci, 0.10, 0.25, 0.40)),
        'evidence': f'NDCI = {ndci:.3f}' if isinstance(ndci, (int, float)) else 'NDCI unavailable',
        'meaning': 'Red-edge response used to screen for chlorophyll-bearing biomass and algal activity.',
        'measurement_status': 'Sentinel-2 spectral indicator',
    })
    rows.append({
        'indicator': 'Surface-water confidence',
        'signal': 'Strong' if (ndwi is not None and ndwi > 0.2) else ('Moderate' if ndwi is not None and ndwi > 0.05 else 'Weak/Unknown'),
        'evidence': f'NDWI = {ndwi:.3f}' if isinstance(ndwi, (int, float)) else 'NDWI unavailable',
        'meaning': 'Indicates how strongly the sampled optical pixels behave like surface water.',
        'measurement_status': 'Water-detection indicator',
    })
    rows.append({
        'indicator': 'Water / land separation',
        'signal': 'Strong' if (mndwi is not None and mndwi > 0.15) else ('Moderate' if mndwi is not None and mndwi > 0.0 else 'Weak/Unknown'),
        'evidence': f'MNDWI = {mndwi:.3f}' if isinstance(mndwi, (int, float)) else 'MNDWI unavailable',
        'meaning': 'Green-SWIR contrast supports water-body separation from surrounding land and built surfaces.',
        'measurement_status': 'Sentinel-2 spectral indicator',
    })
    return rows


def recommendations(assessment: dict[str, Any], industrial_context: dict[str, Any] | None = None, weather: dict[str, Any] | None = None) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    turb = str(assessment.get('turbidity_level', 'Unknown'))
    chl = str(assessment.get('chlorophyll_level', 'Unknown'))
    risk = float(assessment.get('risk_score') or 0)

    if turb in {'High', 'Very High', 'Elevated'}:
        out.append({'priority':'High' if turb in {'High','Very High'} else 'Medium','action':'Trace likely suspended-solids inputs upstream and review erosion, construction runoff, drains and sediment inflows.','why':f'Turbidity spectral signal is {turb}.'})
    if chl in {'High', 'Very High', 'Elevated'}:
        out.append({'priority':'High' if chl in {'High','Very High'} else 'Medium','action':'Review nutrient-loading and stagnant-zone risks, including sewage inflow and wastewater-treatment performance.','why':f'Chlorophyll spectral signal is {chl}.'})

    if industrial_context and industrial_context.get('feature_count', 0):
        nearest = (industrial_context.get('features') or [{}])[0]
        out.append({'priority':'High' if nearest.get('distance_km', 99) < 3 else 'Medium','action':'Review the nearest mapped industrial/wastewater features and prioritize upstream/downstream field verification around the target reach.','why':f"Nearest mapped industrial context: {nearest.get('name','feature')} at ~{nearest.get('distance_km','?')} km."})

    if weather and weather.get('available') and (weather.get('rain_mm') or 0) > 0:
        out.append({'priority':'Medium','action':'Repeat the satellite comparison after the rainfall event because runoff can temporarily change suspended solids and nutrient transport.','why':f"Current rain reported: {weather.get('rain_mm')} mm."})

    if risk >= 60:
        out.append({'priority':'High','action':'Create a field-verification incident for the same coordinates and compare the on-site result with the satellite scene timestamp and spectral indices.','why':f'Spectral risk score is {risk:.1f}/100.'})
    else:
        out.append({'priority':'Routine','action':'Build a time series for this location and watch for deviations from its own historical baseline.','why':'Trend monitoring makes changes easier to identify across repeated scenes.'})

    out.append({'priority':'Validation','action':'Use mapped proximity as investigation context and confirm any source attribution with site evidence before escalation.','why':'The dashboard ranks where to investigate; source attribution needs supporting evidence.'})
    return out
