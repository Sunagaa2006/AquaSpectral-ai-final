@echo off
setlocal EnableExtensions
set "ROOT=%~dp0"
pushd "%ROOT%" >nul 2>nul
if errorlevel 1 (echo [ERROR] Cannot enter project folder.& pause & exit /b 1)

set "PYPATH=%ROOT%.venv\Scripts\python.exe"
if exist "%PYPATH%" (
  "%PYPATH%" "%ROOT%_launcher_v3.py" --stop-only
) else (
  where py >nul 2>nul && py -3 "%ROOT%_launcher_v3.py" --stop-only
  if errorlevel 1 where python >nul 2>nul && python "%ROOT%_launcher_v3.py" --stop-only
)

popd
pause
endlocal
