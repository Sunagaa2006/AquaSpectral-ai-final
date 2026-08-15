# Online Data Sources and Technical References

AquaSpectral AI 3.0 is designed around public web APIs and standards. Provider availability and terms can change, so production deployments should periodically review the provider documentation.

## Sentinel-2 / Earth observation

- Microsoft Planetary Computer STAC API root: `https://planetarycomputer.microsoft.com/api/stac/v1/`
- Microsoft Planetary Computer STAC reading documentation: `https://planetarycomputer.microsoft.com/docs/quickstarts/reading-stac/`
- Planetary Computer Sentinel-2 L2A dataset: `https://planetarycomputer.microsoft.com/dataset/sentinel-2-l2a`
- Copernicus Data Space Ecosystem STAC documentation: `https://documentation.dataspace.copernicus.eu/APIs/STAC.html`
- Copernicus Sentinel-2 data documentation: `https://documentation.dataspace.copernicus.eu/Data/Sentinel2.html`

## Current weather and elevation

- Open-Meteo Forecast API: `https://open-meteo.com/en/docs`
- Open-Meteo Elevation API: `https://open-meteo.com/en/docs/elevation-api`

## Industrial / geographic context

- OpenStreetMap Overpass API: `https://wiki.openstreetmap.org/wiki/Overpass_API`
- OpenStreetMap Overpass QL: `https://wiki.openstreetmap.org/wiki/Overpass_API/Overpass_QL`

## Global water-body discovery

- Wikidata data access: `https://www.wikidata.org/wiki/Help:Data_access`
- Wikidata SPARQL Query Service: `https://query.wikidata.org/sparql`

## Project interpretation rule

External APIs provide data or mapped context. AquaSpectral's local logic is responsible for clearly identifying which values are satellite proxies, which are current environmental context, and which require direct field/laboratory measurement.
