@echo off
cd /d "%~dp0"
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Migrate-Config.ps1" -BrushRestore
set "rc=%errorlevel%"
echo.
pause
exit /b %rc%
