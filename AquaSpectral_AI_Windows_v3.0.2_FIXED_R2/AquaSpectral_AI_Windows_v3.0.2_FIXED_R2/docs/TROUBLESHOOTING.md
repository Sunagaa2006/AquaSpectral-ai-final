# Troubleshooting — AquaSpectral AI 3.0

## One-click launcher fails

Run `CHECK_SYSTEM_V3.bat`. Verify Python detection, internet access and ports 2003/8501.

## GUI works locally but not from another device

1. Confirm both devices are on the same reachable LAN/VLAN.
2. Use the IPv4 printed by the launcher, not `127.0.0.1`.
3. Run `ENABLE_LAN_FIREWALL_AS_ADMIN.bat` once.
4. Check that corporate Wi-Fi/client isolation is not blocking peer devices.

## API port 2003 is already used

Run `STOP_AQUASPECTRAL_V3.bat`, then launch again. If another unrelated application owns port 2003, stop it or change the port consistently in the BAT and documentation.

## Satellite API unreachable

AquaSpectral intentionally refuses to fabricate a satellite result. Check internet/proxy/VPN/DNS/TLS policy and run `CHECK_SYSTEM_V3.bat`.

## No usable scene

Increase the look-back window or scene cloud threshold. A scene can be globally low-cloud but still cloudy over the exact target pixel; AquaSpectral checks the target pixel and may need an older scene.

## Location discovery fails

Wikidata is an optional live service and may rate-limit or time out. Built-in presets remain available, and you can always enter coordinates manually.

## Industrial context fails

OpenStreetMap Overpass can be busy. The core satellite analysis still remains valid; retry later for the optional proximity layer.

## Reset dependencies

Run `RESET_ENV_V3.bat`. This deletes `.venv` only and preserves saved monitoring history.
