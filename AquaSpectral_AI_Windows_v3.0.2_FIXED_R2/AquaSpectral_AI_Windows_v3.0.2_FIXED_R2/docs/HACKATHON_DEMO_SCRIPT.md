# 5-Minute Hackathon Demo Script

## 0:00–0:35 — Problem

“Water bodies are spread across large areas. Field sampling is essential but cannot continuously cover every location. AquaSpectral AI uses live Earth-observation data to prioritize where field teams should inspect.”

## 0:35–1:10 — Prove it is live

1. Open the **Evidence / Proof** tab.
2. Refresh provider proof.
3. Show current HTTP status and check timestamps.
4. Return to Live Monitor.
5. Point out that satellite acquisition time and current API-fetch time are deliberately different.

Key line: “We do not fake today’s image. We show the newest real satellite pass and exactly when it was captured.”

## 1:10–1:50 — Global locations

1. Open **Locations**.
2. Select India.
3. Choose Thamirabarani or another preset.
4. Alternatively select Germany/China/etc. and run **Discover water bodies live**.
5. Load the location into Live Monitor.

Key line: “The country list is global; water bodies can be curated for demos or discovered live.”

## 1:50–2:50 — Live satellite analysis

1. Run the analysis.
2. Show N/S and E/W directional coordinates plus DMS.
3. Show terrain elevation in meters.
4. Show actual scene acquisition UTC, scene age, cloud cover, scene ID and scenes tested.
5. Show the Sentinel layer on the map.

## 2:50–3:40 — Water intelligence

1. Explain NDWI/MNDWI water validation.
2. Explain NDTI turbidity proxy.
3. Explain NDCI chlorophyll proxy.
4. Show A–E spectral screening grade.

Key line: “We separate what the satellite can infer from what requires lab chemistry.”

## 3:40–4:25 — Industry and action

1. Open **Quality & Industry**.
2. Show nearby mapped industrial/wastewater context.
3. Show recommended confirmatory tests and improvement actions.
4. Emphasize: proximity is not pollution attribution.

## 4:25–5:00 — Engineering quality

1. Show **Evidence / Proof** SHA-256.
2. Download JSON evidence.
3. Show Saved Data date/area/time history.
4. Show FastAPI Swagger on port 2003.
5. Mention one-click Windows deployment and LAN access.

Closing line: “AquaSpectral turns a satellite image into a defensible monitoring workflow: live source, auditable timestamp, spectral evidence, contextual risk and a clear next action.”
