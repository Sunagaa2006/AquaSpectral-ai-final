@echo off
setlocal EnableExtensions
set "ROOT=%~dp0"
pushd "%ROOT%" >nul 2>nul
if errorlevel 1 (echo [ERROR] Cannot enter project folder.& pause & exit /b 1)
echo This removes only AquaSpectral's local .venv. Saved monitoring data is NOT deleted.
choice /M "Continue"
if errorlevel 2 (popd & exit /b)
if exist "%ROOT%.venv" rmdir /s /q "%ROOT%.venv"
echo Environment removed. Run START_AQUASPECTRAL_V3.bat to rebuild.
popd
pause
