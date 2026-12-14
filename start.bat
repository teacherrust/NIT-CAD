@echo off
rem NIT-CAD starten (beim ersten Start und nach einem Update werden die Python-Pakete eingerichtet)
cd /d "%~dp0"
rem Umgebung fehlt oder ist kaputt (z. B. Python inzwischen deinstalliert): neu anlegen
if not exist ".venv\Scripts\pythonw.exe" goto neu
".venv\Scripts\python.exe" -c "import sys" >nul 2>&1 || goto neu
goto pakete

:neu
echo Ersteinrichtung - bitte warten, das dauert ein paar Minuten. Fenster nicht schliessen!
if exist ".venv" rmdir /s /q ".venv"
py -3.13 -m venv .venv 2>nul || python -m venv .venv
if not exist ".venv\Scripts\python.exe" goto ohne_python

:pakete
rem Pakete beim ersten Start und nach jeder Aenderung von requirements.txt installieren
fc /b requirements.txt ".venv\requirements.txt" >nul 2>&1
if not errorlevel 1 goto starten
echo Python-Pakete werden eingerichtet - bitte warten ...
rem pip fehlt, wenn die Ersteinrichtung abgebrochen wurde: nachinstallieren
".venv\Scripts\python.exe" -m pip --version >nul 2>&1 || ".venv\Scripts\python.exe" -m ensurepip --upgrade
".venv\Scripts\python.exe" -m pip --version >nul 2>&1 || goto ohne_pip
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fehler
copy /y requirements.txt ".venv\requirements.txt" >nul

:starten
if /i "%1"=="debug" (
    ".venv\Scripts\python.exe" app\main.py
    pause
) else (
    start "" ".venv\Scripts\pythonw.exe" app\main.py
)
exit /b 0

:ohne_python
echo.
echo Python wurde nicht gefunden. Bitte Python 3.13 von https://www.python.org installieren
echo (beim Installieren den Haken bei "Add python.exe to PATH" setzen) und start.bat noch einmal starten.
pause
exit /b 1

:ohne_pip
echo.
echo Diesem Python fehlt pip. Bitte den Ordner .venv loeschen, Python 3.13 von https://www.python.org
echo neu installieren und start.bat noch einmal starten.
pause
exit /b 1

:fehler
echo.
echo Die Python-Pakete konnten nicht installiert werden (siehe Meldungen oben).
echo Internetverbindung pruefen und start.bat noch einmal starten.
pause
exit /b 1
