@echo off
setlocal
cd /d "%~dp0"
set "PYW=%~dp0..\groundstation\.venv\Scripts\pythonw.exe"
if exist "%PYW%" (
    start "" "%PYW%" "%~dp0main.py"
) else (
    echo Project venv not found, trying system Python...
    py -3 "%~dp0main.py"
    if errorlevel 1 pause
)
endlocal
