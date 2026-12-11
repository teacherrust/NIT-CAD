#!/usr/bin/env bash
# NIT-CAD starten – Linux und macOS
# Beim ersten Start wird die Python-Umgebung eingerichtet (ein paar Minuten).
# Aufruf:  bash start.sh        (oder ./start.sh nach chmod +x start.sh)
#          bash start.sh debug  (Ausgaben im Terminal lassen)
set -u
cd "$(dirname "$0")" || exit 1

# eigener Ordner je Betriebssystem, damit ein gemeinsamer Ordner (USB-Stick, Netzlaufwerk)
# nicht mit der Windows-Umgebung (.venv) kollidiert
VENV=".venv-$(uname -s | tr '[:upper:]' '[:lower:]')"

PY=""
for c in python3.13 python3.12 python3.11 python3.10 python3; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
        PY="$c"
        break
    fi
done
if [ -z "$PY" ]; then
    echo "Python 3.10 oder neuer wurde nicht gefunden."
    if [ "$(uname -s)" = "Darwin" ]; then
        echo "Bitte von https://www.python.org/downloads/ installieren (oder: brew install python@3.13)."
    else
        echo "Bitte installieren, z. B.:  sudo apt install python3 python3-venv"
    fi
    exit 1
fi

if [ ! -x "$VENV/bin/python" ]; then
    echo "Ersteinrichtung – bitte warten, das dauert ein paar Minuten ..."
    if ! "$PY" -m venv "$VENV"; then
        echo "Die Python-Umgebung konnte nicht angelegt werden."
        echo "Unter Debian/Ubuntu fehlt oft das Paket python3-venv:  sudo apt install python3-venv"
        exit 1
    fi
fi
# Pakete beim ersten Start und nach jeder Änderung von requirements.txt installieren
if ! cmp -s requirements.txt "$VENV/.requirements.txt"; then
    "$VENV/bin/python" -m pip install --upgrade pip >/dev/null
    if "$VENV/bin/python" -m pip install -r requirements.txt; then
        cp requirements.txt "$VENV/.requirements.txt"
    else
        echo "Die Pakete konnten nicht installiert werden (Internetverbindung?)."
        exit 1
    fi
fi

if [ "$(uname -s)" = "Linux" ]; then
    # Qt braucht unter Linux libxcb-cursor; fehlt sie, startet das Fenster nicht
    if command -v ldconfig >/dev/null 2>&1 && ! ldconfig -p 2>/dev/null | grep -q libxcb-cursor; then
        echo "Hinweis: Die Bibliothek libxcb-cursor fehlt evtl. – falls das Fenster nicht erscheint:"
        echo "         sudo apt install libxcb-cursor0"
    fi
fi

if [ "${1:-}" = "debug" ]; then
    exec "$VENV/bin/python" app/main.py
fi
exec "$VENV/bin/python" app/main.py "$@"
