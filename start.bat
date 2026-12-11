@echo off
rem NIT-CAD starten (beim ersten Start und nach einem Update werden die Python-Pakete eingerichtet)
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    echo Ersteinrichtung - bitte warten, das dauert ein paar Minuten ...
    py -3.13 -m venv .venv 2>nul || python -m venv .venv
)
rem Pakete beim ersten Start und nach jeder Aenderung von requirements.txt installieren
fc /b requirements.txt ".venv\requirements.txt" >nul 2>&1
if errorlevel 1 (
    echo Python-Pakete werden eingerichtet - bitte warten ...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt && copy /y requirements.txt ".venv\requirements.txt" >nul
)
if /i "%1"=="debug" (
    ".venv\Scripts\python.exe" app\main.py
    pause
) else (
    start "" ".venv\Scripts\pythonw.exe" app\main.py
)
