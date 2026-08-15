# Windows Installation and LAN Launch

## One click

Run `START_AQUASPECTRAL_V3.bat`.

The BAT:

1. Detects Python.
2. If Python is missing and `winget` is available, attempts to install Python 3.12 for the current user.
3. Creates `.venv` inside the project.
4. Updates pip/setuptools/wheel.
5. Installs `requirements.txt`.
6. Detects a non-loopback IPv4 address.
7. Starts FastAPI on `0.0.0.0:2003`.
8. Starts Streamlit on `0.0.0.0:8501`.
9. Opens the local GUI in the default browser.
10. Prints both localhost and LAN URLs.

## BAT files

- `START_AQUASPECTRAL_V3.bat` — one-click install/update + API + GUI.
- `INSTALL_ONLY_V3.bat` — install/update dependencies only.
- `RUN_ONLY_V3.bat` — start API + GUI without reinstalling.
- `STOP_AQUASPECTRAL_V3.bat` — terminate processes listening on 2003 and 8501.
- `CHECK_SYSTEM_V3.bat` — Python, IPv4, internet endpoint and port diagnostics.
- `ENABLE_LAN_FIREWALL_AS_ADMIN.bat` — creates inbound TCP firewall rules for 2003 and 8501.
- `RESET_ENV_V3.bat` — deletes only `.venv`; saved data remains.

## LAN access

On another device connected to the same LAN/Wi-Fi, browse to:

- GUI: `http://<PC-IP>:8501`
- API docs: `http://<PC-IP>:2003/docs`

If local access works but another device cannot connect, run the firewall BAT once as administrator and verify the network profile/routing policy.
