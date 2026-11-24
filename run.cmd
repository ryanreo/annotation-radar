@echo off
setlocal
cd /d "%~dp0"
echo Scanning public job sources...
python -m annotation_radar scan %*
if errorlevel 1 (
  echo Scan failed. Check that Python 3.10+ is installed and on PATH.
  pause
  exit /b 1
)
echo.
echo Starting the dashboard (the exact URL is printed below).
python -m annotation_radar serve
pause
