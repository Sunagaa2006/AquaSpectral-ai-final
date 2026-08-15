@echo off
net session >nul 2>&1
if %errorlevel% neq 0 (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
netsh advfirewall firewall delete rule name="AquaSpectral API 2003" >nul 2>&1
netsh advfirewall firewall delete rule name="AquaSpectral GUI 8501" >nul 2>&1
netsh advfirewall firewall add rule name="AquaSpectral API 2003" dir=in action=allow protocol=TCP localport=2003
netsh advfirewall firewall add rule name="AquaSpectral GUI 8501" dir=in action=allow protocol=TCP localport=8501
echo.
echo LAN firewall rules added for TCP 2003 and 8501.
pause
