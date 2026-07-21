@echo off
REM Launches the Mini Reporter dashboard: installs/updates dependencies if
REM needed, starts the local server, and opens the dashboard in your browser.
REM Close this window (or Ctrl+C) to stop the scheduler and server.

cd /d "%~dp0"

python -m pip install -r requirements.txt --quiet --disable-pip-version-check

echo.
echo Starting Mini Reporter Dashboard...
echo Your browser will open automatically in a moment.
echo Keep this window open - closing it stops the scheduler.
echo.

python dashboard\app.py

pause
