@echo off
setlocal
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m src.aio_scheduled_collector
) else (
    py -3.11 -m src.aio_scheduled_collector
)

exit /b %ERRORLEVEL%
