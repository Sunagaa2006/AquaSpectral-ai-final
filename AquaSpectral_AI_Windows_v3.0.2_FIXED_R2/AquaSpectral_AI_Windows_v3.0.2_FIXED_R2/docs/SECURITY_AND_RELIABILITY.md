# Security and Reliability Notes

## Network exposure

The v3 launcher binds the API and GUI to `0.0.0.0` so they can be opened from the local network. This is convenient for a hackathon/tablet demo but is **not an internet-production security configuration**.

For production deployment add:

- authentication/authorization
- HTTPS/TLS termination
- reverse proxy
- rate limiting
- firewall allow-listing
- secrets management
- audit logging
- persistent database instead of local JSONL if multiple users are expected

## Credentials

This build does not require embedding a paid API key for its core provider checks. Do not hard-code future credentials into source code or BAT files.

## Fail-closed live result

When the satellite provider is unavailable, the GUI reports the failure instead of displaying hard-coded water-quality values.

## External API variability

Wikidata, OpenStreetMap/Overpass, Open-Meteo and satellite services are external systems. Their response time, rate limits and availability can vary. The main satellite result is isolated from optional context failures where possible.
