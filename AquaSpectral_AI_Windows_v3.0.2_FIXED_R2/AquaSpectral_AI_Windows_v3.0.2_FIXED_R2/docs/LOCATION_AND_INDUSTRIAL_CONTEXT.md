# Locations, Industrial Context and Country Monitoring

## Country selector

The GUI uses the ISO country catalogue supplied by `pycountry`, so the Locations tab is not limited to a few hard-coded countries.

## Built-in presets

High-value demo locations are included for countries such as India, China, Germany, the United States, South Korea, Singapore, Malaysia, the United Kingdom, France, Japan, Australia and Brazil.

India includes examples such as:

- Thamirabarani River — Tirunelveli/Thoothukudi corridor
- Noyyal River — Tiruppur
- Cauvery River — Erode
- Yamuna — Delhi
- Ganga — Varanasi
- Chilika Lake
- Vembanad Lake
- Hirakud Reservoir
- Mettur / Stanley Reservoir
- Ennore Creek

These are location presets only. They do not contain hard-coded water-quality values.

## Live discovery for any country

The **Discover water bodies live** button queries Wikidata for geocoded entities typed as river, lake, reservoir or dam and associated with the selected ISO country. Results are marked with source provenance.

## Industrial proximity

The engine queries OpenStreetMap/Overpass inside the chosen radius for mapped features such as:

- industrial land use
- industrial features
- works
- wastewater plants
- waste-transfer facilities

Returned entries include distance from the water target when coordinates are available.

### Important interpretation rule

A nearby industry or wastewater facility is **not proof of pollution or source attribution**. AquaSpectral displays it as investigation context and recommends upstream/downstream sampling plus appropriate chemistry. Source attribution requires hydrology/flow direction, discharge evidence and field/lab confirmation.
