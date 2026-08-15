@echo off
setlocal EnableExtensions
set "ROOT=%~dp0"
pushd "%ROOT%" >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Cannot enter project folder: %ROOT%
  pause
  exit /b 1
)
title AquaSpectral AI 3.0.2 - Clean Restart Run Only
set "PYTHONUTF8=1"

for %%F in (requirements.txt app.py api_server.py _launcher_v3.py) do (
  if not exist "%ROOT%%%F" (
    echo [ERROR] Package incomplete. Missing: %ROOT%%%F
    echo Extract the FULL ZIP and run from inside the extracted project folder.
    popd
    pause
    exit /b 2
  )
)

if not exist "%ROOT%.venv\Scripts\python.exe" (
  echo Environment missing. Launching one-click installer...
  popd
  call "%ROOT%START_AQUASPECTRAL_V3.bat"
  exit /b
)

"%ROOT%.venv\Scripts\python.exe" "%ROOT%_launcher_v3.py" --fresh
if errorlevel 1 (
  echo.
  echo [ERROR] Launch failed. Check:
  echo   %ROOT%logs\api.stderr.log
  echo   %ROOT%logs\gui.stderr.log
  popd
  pause
  exit /b 1
)

echo.
popd
pause
exit /b 0
