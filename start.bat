@echo off
rem NIT-CAD starten (beim ersten Start wird die Python-Umgebung eingerichtet)
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    echo Ersteinrichtung - bitte warten, das dauert ein paar Minuten ...
    py -3.13 -m venv .venv 2>nul || python -m venv .venv
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)
if /i "%1"=="debug" (
    ".venv\Scripts\python.exe" app\main.py
    pause
) else (
    start "" ".venv\Scripts\pythonw.exe" app\main.py
)
