# Windows Installation Guide — v3.0

Use `START_AQUASPECTRAL_V3.bat` for the full one-click workflow. It detects/installs Python when possible, creates `.venv`, installs dependencies, detects the PC IPv4, starts FastAPI on `0.0.0.0:2003`, starts Streamlit on `0.0.0.0:8501`, and opens the GUI.

For LAN access from another device, use the URLs printed by the launcher. If Windows Firewall blocks them, run `ENABLE_LAN_FIREWALL_AS_ADMIN.bat` once.

See `WINDOWS_LAUNCH_GUIDE.md` for the complete launcher matrix and troubleshooting sequence.
