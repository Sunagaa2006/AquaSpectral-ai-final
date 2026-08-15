# Water-Quality Algorithms

## Sentinel-2 bands used

| Asset | Approximate role in this project |
|---|---|
| B03 | Green |
| B04 | Red |
| B05 | Red edge |
| B08 | Near infrared |
| B11 | Short-wave infrared |
| SCL | Scene Classification Layer |

## Spectral indices

### NDWI — Normalized Difference Water Index

`NDWI = (B03 - B08) / (B03 + B08)`

Used primarily to support water-pixel identification.

### MNDWI — Modified NDWI

`MNDWI = (B03 - B11) / (B03 + B11)`

Provides an additional water-detection signal, especially where built surfaces or mixed pixels complicate NDWI.

### NDTI — Normalized Difference Turbidity Index

`NDTI = (B04 - B03) / (B04 + B03)`

Used as an optical turbidity/suspended-sediment proxy. It is **not direct NTU** unless a site-specific regression is calibrated against field measurements.

### NDCI — Normalized Difference Chlorophyll Index

`NDCI = (B05 - B04) / (B05 + B04)`

Used as a chlorophyll/algal activity proxy. It is **not direct chlorophyll-a concentration** unless calibrated for the specific water body and sensor conditions.

## Cloud and invalid-pixel rejection

SCL values treated as unusable include no-data/saturated pixels, cloud shadow, medium/high probability cloud, cirrus and snow/ice. Water class SCL=6 is accepted strongly.

## Local sampling

With a non-zero sampling radius the engine creates a 3×3 grid centered on the target coordinate. Each usable sample is classified as cloud/invalid, water or non-water. The final spectral bands are the median of selected usable water pixels. Median aggregation is robust against individual noisy or mixed pixels.

## Water confidence

`water_confidence = usable water samples / usable non-cloud samples`

If the exact center pixel is positively classified as water, the confidence has a minimum support floor in the current heuristic.

## Spectral risk score

The current AquaSpectral heuristic combines normalized NDTI and NDCI risk components, with a small penalty for lower water confidence. It creates an A–E screening grade. This is a project prioritization score, **not a statutory water-quality classification**.

## Calibrated outputs

`config/calibration.json` can enable linear site-specific calibration:

`estimated_value = a × index + b`

Keep calibration disabled until coefficients are fitted using paired satellite/field data from the same water body and similar acquisition conditions.
