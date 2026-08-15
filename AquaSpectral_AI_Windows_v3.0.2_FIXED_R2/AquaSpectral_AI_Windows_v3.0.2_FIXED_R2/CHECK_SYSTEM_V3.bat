@echo off
setlocal EnableExtensions EnableDelayedExpansion
set "ROOT=%~dp0"
pushd "%ROOT%" >nul 2>nul
if errorlevel 1 (echo [ERROR] Cannot enter project folder.& pause & exit /b 1)
echo ================================================================
echo AquaSpectral AI 3.0.2 - System / Local Server Check
echo ================================================================
echo Project folder: %ROOT%
echo.
echo [Required package files]
for %%F in (requirements.txt app.py api_server.py _launcher_v3.py) do (
  if exist "%ROOT%%%F" (echo OK      %%F) else (echo MISSING %%F)
)

echo.
echo [Python]
where py 2>nul
where python 2>nul
if exist "%ROOT%.venv\Scripts\python.exe" "%ROOT%.venv\Scripts\python.exe" --version

echo.
echo [Runtime imports]
if exist "%ROOT%.venv\Scripts\python.exe" "%ROOT%.venv\Scripts\python.exe" -c "import fastapi,uvicorn,streamlit,folium,pandas,requests,pycountry; print('IMPORTS OK')"

echo.
echo [System IPv4]
powershell -NoProfile -Command "Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object {$_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254*'} | Format-Table IPAddress,InterfaceAlias,PrefixLength -AutoSize"

echo.
echo [Ports]
netstat -ano | findstr ":2003"
netstat -ano | findstr ":8501"

echo.
echo [Local HTTP probes]
powershell -NoProfile -Command "$urls=@('http://127.0.0.1:2003/','http://127.0.0.1:2003/docs','http://127.0.0.1:8501/_stcore/health','http://127.0.0.1:8501/'); foreach($u in $urls){try{$r=Invoke-WebRequest -UseBasicParsing -Uri $u -TimeoutSec 5; Write-Host ('OK ' + [int]$r.StatusCode + '  ' + $u)}catch{Write-Host ('FAIL  ' + $u + '  ' + $_.Exception.Message)}}"

echo.
echo [Recent API error log]
if exist "%ROOT%logs\api.stderr.log" powershell -NoProfile -Command "Get-Content -Path '%ROOT%logs\api.stderr.log' -Tail 30"

echo.
echo [Recent GUI error log]
if exist "%ROOT%logs\gui.stderr.log" powershell -NoProfile -Command "Get-Content -Path '%ROOT%logs\gui.stderr.log' -Tail 30"

echo.
popd
pause
endlocal
