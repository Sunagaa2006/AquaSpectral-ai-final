# Site-Specific Calibration Guide

## Why calibration is required

NDTI and NDCI are dimensionless spectral indices. There is no single globally valid equation converting every river/lake's NDTI into NTU or every NDCI into chlorophyll-a concentration. Water color, bottom reflectance, dissolved organic matter, sediment mineralogy, atmosphere and sensor geometry can change the relationship.

For this reason, `config/calibration.json` ships with both absolute-output models disabled.

## Minimum practical workflow

1. Select the target water body and representative stations.
2. On Sentinel-2 overpass dates, collect field/lab measurements close in time to the satellite acquisition.
3. Record accurate latitude/longitude for every sample.
4. Run AquaSpectral for those coordinates/scenes and export the spectral results.
5. Build a dataset with columns such as:

```text
lat, lon, acquisition_time,
B03, B04, B05, B08, B11,
NDWI, NDTI, NDCI,
turbidity_NTU, TSS_mg_L, chlorophyll_a_ug_L
```

6. Split data by date/location into training and held-out validation subsets.
7. Fit a model appropriate for your sample size and physics.
8. Report RMSE/MAE/R² and error by season/concentration range.
9. Only enable absolute outputs if validation is adequate for the intended use.

## Linear calibration supported by default

AquaSpectral currently supports:

```text
output = a * index + b
```

Example structure:

```json
"turbidity_ntu": {
  "enabled": true,
  "index": "ndti",
  "formula": "linear",
  "a": 145.0,
  "b": 42.0,
  "unit": "NTU"
}
```

Do not copy demonstration coefficients from papers or other rivers without validating them on your site.

## Editing calibration.json

Open `config/calibration.json` in Notepad or VS Code. Replace `a` and `b` with your validated coefficients and set `enabled` to `true`.

Restart the app after editing.

## Recommended advanced model extension

For a stronger research system, train a Random Forest/XGBoost model using spectral bands + indices, then serialize the validated model and load it in the app. Keep a model metadata file containing:

- Training water body/region.
- Date range.
- Number of samples.
- Target parameter/unit.
- Validation metrics.
- Feature list.
- Model version/hash.

Do not silently apply a model outside its validated geographic/seasonal domain.
