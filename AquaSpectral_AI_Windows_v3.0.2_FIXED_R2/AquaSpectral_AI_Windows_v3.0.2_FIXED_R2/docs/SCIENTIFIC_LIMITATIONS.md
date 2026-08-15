# Scientific Scope and Limitations

## What the system can defensibly screen from Sentinel-2

- surface-water presence / water-pixel confidence
- optical turbidity / suspended-sediment signal
- chlorophyll / algal activity signal
- spatial changes and repeat-scene trends
- cloud and scene-quality metadata

## What this workflow does not directly measure

- pH
- dissolved oxygen
- biochemical oxygen demand (BOD)
- chemical oxygen demand (COD)
- electrical conductivity / total dissolved solids
- bacteria and pathogens
- arsenic, lead, mercury, chromium or other heavy metals
- pesticides/individual organic pollutants
- statutory drinking-water or discharge compliance

These require in-situ sensors, laboratory methods or separately calibrated data sources.

## Why this limitation is a strength

A hackathon prototype becomes less credible if it displays laboratory-style concentrations that cannot be derived from its sensor. AquaSpectral therefore shows explicit proxy status and recommends the correct confirmatory tests. This makes the provenance chain auditable and prevents false precision.

## Industry context limitation

OpenStreetMap proximity is a mapped-location inventory. It cannot prove whether a facility is currently operating, discharging, compliant/non-compliant, or responsible for a detected signal.

## Satellite timing limitation

Sentinel-2 is not a continuously staring camera. The newest usable acquisition may be several days old because of orbital revisit and cloud cover. AquaSpectral displays scene age instead of hiding it.
