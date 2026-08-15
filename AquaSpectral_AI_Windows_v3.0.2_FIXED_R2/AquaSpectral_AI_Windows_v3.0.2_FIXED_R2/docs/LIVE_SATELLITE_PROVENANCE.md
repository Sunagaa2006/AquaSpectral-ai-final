# Live Satellite Retrieval and Proof

## What “live” means in AquaSpectral

When the user presses **RUN LIVE SATELLITE ANALYSIS**, the software performs an internet request at that moment to the satellite data catalogue. It does not read a hard-coded scene list. The newest available Sentinel-2 L2A items are sorted by their acquisition timestamp.

Because Sentinel-2 is an orbiting imaging mission, a new scene is not available every second. The scientifically correct proof therefore has two different clocks:

- **API/query time:** when AquaSpectral contacted the internet provider.
- **Satellite acquisition time:** when the satellite actually captured the selected scene.

The difference is displayed as **scene age**.

## Evidence fields

Every successful analysis records:

- provider name
- collection name
- satellite item/scene ID
- satellite platform when present in metadata
- MGRS tile when present
- actual acquisition UTC
- latest catalogue scene timestamp seen for the coordinate
- selected-scene cloud cover
- live query timestamp
- search start and completion timestamp
- number of scenes tested before a usable target pixel was found
- water sample count and water confidence
- report generation UTC
- SHA-256 fingerprint of the report payload

## Why the “latest usable scene” may not be the newest catalogue scene

A newest scene can be cloudy exactly over the requested water body even when its whole-scene cloud percentage is acceptable. AquaSpectral therefore evaluates scenes newest-first and may select the next recent scene whose target pixel is not cloud, shadow or snow. Both the newest catalogue time and the actually used scene time are displayed so the decision is auditable.

## Satellite source

Primary source in this build:

- Sentinel-2 Level-2A collection through Microsoft Planetary Computer STAC/Data services.

Provider-health panel also checks the Copernicus Data Space Ecosystem STAC endpoint as independent live infrastructure evidence.
