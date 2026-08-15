@echo off
setlocal EnableExtensions EnableDelayedExpansion
set "ROOT=%~dp0"
pushd "%ROOT%" >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Cannot enter the AquaSpectral project folder:
  echo   %ROOT%
  echo Move/extract the COMPLETE AquaSpectral folder to a normal local path and run again.
  pause
  exit /b 1
)

title AquaSpectral AI 3.0.2 - One Click Installer + Clean Restart
color 0B
set "PYTHONUTF8=1"

echo ================================================================
echo   AquaSpectral AI 3.0.2 - ONE CLICK INSTALL + CLEAN RESTART
echo   Live Sentinel-2 Water Intelligence Platform
echo ================================================================
echo.
echo Project folder:
echo   %ROOT%
echo.

rem Validate the package BEFORE changing/stopping anything.
for %%F in (requirements.txt app.py api_server.py _launcher_v3.py) do (
  if not exist "%ROOT%%%F" (
    echo [ERROR] AquaSpectral package is incomplete.
    echo Missing: %ROOT%%%F
    echo.
    echo Do NOT run only the BAT file by itself.
    echo Extract the FULL ZIP, open the extracted AquaSpectral folder,
    echo and then double-click START_AQUASPECTRAL_V3.bat.
    popd
    pause
    exit /b 2
  )
)

echo [0/7] Package files verified.

set "PYEXE="
where py >nul 2>nul && set "PYEXE=py -3"
if not defined PYEXE where python >nul 2>nul && set "PYEXE=python"

if not defined PYEXE (
  echo [1/7] Python not found. Trying Windows Package Manager...
  where winget >nul 2>nul || goto :NO_PYTHON
  winget install --id Python.Python.3.12 -e --scope user --accept-package-agreements --accept-source-agreements
  if exist "%LocalAppData%\Programs\Python\Python312\python.exe" set "PYEXE=%LocalAppData%\Programs\Python\Python312\python.exe"
  if not defined PYEXE where py >nul 2>nul && set "PYEXE=py -3.12"
) else (
  echo [1/7] Python detected.
)
if not defined PYEXE goto :NO_PYTHON

%PYEXE% --version || goto :FAIL

if not exist "%ROOT%.venv\Scripts\python.exe" (
  echo [2/7] Creating isolated AquaSpectral environment...
  %PYEXE% -m venv "%ROOT%.venv" || goto :FAIL
) else (
  echo [2/7] Existing local environment found.
)

echo [3/7] Updating pip...
"%ROOT%.venv\Scripts\python.exe" -m pip install --upgrade pip setuptools wheel || goto :FAIL

echo [4/7] Installing/updating dependencies from:
echo       %ROOT%requirements.txt
"%ROOT%.venv\Scripts\python.exe" -m pip install -r "%ROOT%requirements.txt" || goto :FAIL

echo [5/7] Verifying runtime imports...
"%ROOT%.venv\Scripts\python.exe" -c "import fastapi,uvicorn,streamlit,folium,pandas,requests,pycountry; print('Runtime import check: OK')" || goto :ENV_FAIL

echo [6/7] Clean restart: stopping previous AquaSpectral API/GUI and starting THIS build...
"%ROOT%.venv\Scripts\python.exe" "%ROOT%_launcher_v3.py" --fresh
if errorlevel 1 goto :LAUNCH_FAIL

echo [7/7] Browser launch requested after both NEW services became READY.
echo.
echo If another device cannot open the LAN URL, run:
echo   ENABLE_LAN_FIREWALL_AS_ADMIN.bat
echo.
popd
pause
exit /b 0

:NO_PYTHON
echo.
echo [ERROR] Python could not be found or installed automatically.
echo Install Python 3.12 or newer, enable Add Python to PATH, then run this BAT again.
popd
pause
exit /b 1

:ENV_FAIL
echo.
echo [ERROR] Packages installed but one or more modules cannot import in this Python runtime.
echo Recommended fix: run RESET_ENV_V3.bat and then START_AQUASPECTRAL_V3.bat again.
popd
pause
exit /b 1

:LAUNCH_FAIL
echo.
echo [ERROR] API or GUI failed its local health check.
echo Exact crash details are saved in:
echo   %ROOT%logs\api.stderr.log
echo   %ROOT%logs\gui.stderr.log
echo.
echo You can also run CHECK_SYSTEM_V3.bat for diagnostics.
popd
pause
exit /b 1

:FAIL
echo.
echo [ERROR] Setup failed.
echo Project folder: %ROOT%
echo Requirements:   %ROOT%requirements.txt
echo Run CHECK_SYSTEM_V3.bat for diagnostics.
popd
pause
exit /b 1
