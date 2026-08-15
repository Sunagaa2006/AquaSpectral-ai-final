@echo off
setlocal EnableExtensions
set "ROOT=%~dp0"
pushd "%ROOT%" >nul 2>nul
if errorlevel 1 (echo [ERROR] Cannot enter project folder.& pause & exit /b 1)

for %%F in (requirements.txt app.py api_server.py) do (
  if not exist "%ROOT%%%F" (
    echo [ERROR] Package incomplete. Missing: %ROOT%%%F
    echo Extract the FULL ZIP first.
    popd
    pause
    exit /b 2
  )
)

set "PYEXE="
where py >nul 2>nul && set "PYEXE=py -3"
if not defined PYEXE where python >nul 2>nul && set "PYEXE=python"
if not defined PYEXE (
  where winget >nul 2>nul || (echo Python and winget are unavailable.& popd & pause & exit /b 1)
  winget install --id Python.Python.3.12 -e --scope user --accept-package-agreements --accept-source-agreements
  if exist "%LocalAppData%\Programs\Python\Python312\python.exe" set "PYEXE=%LocalAppData%\Programs\Python\Python312\python.exe"
)
if not defined PYEXE (echo Python detection failed.& popd & pause & exit /b 1)
if not exist "%ROOT%.venv\Scripts\python.exe" %PYEXE% -m venv "%ROOT%.venv"
"%ROOT%.venv\Scripts\python.exe" -m pip install --upgrade pip setuptools wheel
"%ROOT%.venv\Scripts\python.exe" -m pip install -r "%ROOT%requirements.txt"
if errorlevel 1 (echo [ERROR] Dependency install failed.& popd & pause & exit /b 1)
echo.
echo AquaSpectral AI 3.0.2 dependencies installed from:
echo   %ROOT%requirements.txt
popd
pause
endlocal
