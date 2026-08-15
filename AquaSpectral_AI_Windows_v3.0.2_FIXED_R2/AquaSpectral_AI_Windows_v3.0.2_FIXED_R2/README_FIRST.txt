AQUASPECTRAL AI 3.0.2 - STARTUP HOTFIX
========================================

IMPORTANT: Extract the FULL ZIP. Then run START_AQUASPECTRAL_V3.bat from inside the extracted AquaSpectral folder.
The launcher now uses absolute paths, verifies requirements.txt/app.py/api_server.py, stops previous AquaSpectral API/GUI processes, and starts this build fresh.

AQUASPECTRAL AI 3.0.2 — UPDATED BUILD
========================================

FASTEST START ON WINDOWS
1. Extract the ZIP completely.
2. Double-click START_AQUASPECTRAL_V3.bat.
3. The BAT creates/updates the Python environment, installs dependencies, starts:
   - FastAPI backend on 0.0.0.0:2003
   - Streamlit GUI on 0.0.0.0:8501
4. The launcher waits until BOTH API and GUI pass local HTTP health checks; only then the browser opens automatically.
5. For access from another device on the same LAN, use the detected PC IPv4 shown by the BAT and GUI.
6. If Windows Firewall blocks LAN access, run ENABLE_LAN_FIREWALL_AS_ADMIN.bat once.
7. If startup fails, read logs\api.stderr.log and logs\gui.stderr.log, or run CHECK_SYSTEM_V3.bat. The launcher no longer reports success when a server has actually crashed.

LIVE-DATA PRINCIPLE
- AquaSpectral does not generate a fake satellite result when the satellite/API is offline.
- It searches the live Sentinel-2 L2A catalogue and uses the most recent usable scene after cloud/pixel validation.
- The GUI displays the actual satellite acquisition timestamp, item/scene ID, provider query time, scene age, cloud cover and report SHA-256.
- Current internet context (weather/elevation/industrial proximity) is fetched separately and timestamped separately.

IMPORTANT SCIENTIFIC NOTE
Sentinel-2 multispectral data can support optical water screening such as water detection, turbidity/suspended-sediment signal and chlorophyll/algal signal. It does not directly measure pH, DO, BOD, COD, pathogens, heavy metals or regulatory compliance. Those require field sensors/laboratory tests and site calibration.
