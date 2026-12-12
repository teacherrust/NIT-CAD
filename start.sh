#!/usr/bin/env bash
# NIT-CAD starten – Linux und macOS
# Beim ersten Start wird die Python-Umgebung eingerichtet (ein paar Minuten).
#
# Aufruf:  bash start.sh          starten
#          bash start.sh menue    zusätzlich NIT-CAD ins App-Menü eintragen (Linux), danach per Klick starten
#          bash start.sh debug    Ausgaben im Terminal lassen
#
# Ohne Internet (oder wenn das Schulnetz den pip-Server sperrt): die Python-Pakete als .whl-Dateien in den
# Ordner "pakete" neben diesem Skript legen oder den Ordner angeben:
#          NITCAD_PAKETE="/pfad/zu/den/paketen" bash start.sh
# Große Pakete dürfen in Teilen vorliegen (name.whl.teil00, name.whl.teil01, …), sie werden zusammengesetzt.
set -u
cd "$(dirname "$0")" || exit 1
HIER="$(pwd)"

# eigener Ordner je Betriebssystem, damit ein gemeinsamer Ordner (USB-Stick, Netzlaufwerk)
# nicht mit der Windows-Umgebung (.venv) kollidiert
VENV=".venv-$(uname -s | tr '[:upper:]' '[:lower:]')"

# --- Gestartet per Klick (ohne Terminal)? Dann Einrichtung und Fehler in einem Terminalfenster zeigen. ---
im_terminal_neu_starten() {
    [ -t 1 ] && return 1                      # läuft schon in einem Terminal
    [ "${NITCAD_IM_TERMINAL:-}" = "1" ] && return 1
    for t in gnome-terminal x-terminal-emulator konsole xfce4-terminal mate-terminal xterm; do
        if command -v "$t" >/dev/null 2>&1; then
            export NITCAD_IM_TERMINAL=1
            case "$t" in
                gnome-terminal) exec gnome-terminal -- bash "$HIER/start.sh" "$@" ;;
                *)              exec "$t" -e bash "$HIER/start.sh" "$@" ;;
            esac
        fi
    done
    return 1
}

# Fehler melden; im eigens geöffneten Terminal warten, damit man die Meldung lesen kann
fehler() {
    echo
    for zeile in "$@"; do echo "$zeile"; done
    if [ "${NITCAD_IM_TERMINAL:-}" = "1" ]; then
        echo
        read -r -p "Zum Schließen Enter drücken ..." _
    fi
    exit 1
}

# --- Eintrag im App-Menü (nur Linux) ---
menue_eintragen() {
    [ "$(uname -s)" = "Linux" ] || return 0
    local ziel="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
    mkdir -p "$ziel" || return 0
    cat > "$ziel/nit-cad.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=NIT-CAD
Comment=Konstruieren mit KI – sofort in 3D
Exec=bash "$HIER/start.sh"
Path=$HIER
Icon=$HIER/app/icons/nitcad_256.png
Terminal=false
Categories=Education;Graphics;Engineering;
StartupWMClass=NIT-CAD
EOF
    chmod +x "$ziel/nit-cad.desktop" 2>/dev/null
    command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$ziel" >/dev/null 2>&1
    echo "NIT-CAD steht jetzt im App-Menü (Suche: NIT-CAD)."
    echo "Wird der Ordner verschoben, einfach noch einmal  bash start.sh menue  ausführen."
}

PY=""
for c in python3.13 python3.12 python3.11 python3.10 python3; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
        PY="$c"
        break
    fi
done

# Muss noch etwas eingerichtet werden? Dann (per Klick gestartet) ein Terminal öffnen.
ARBEIT=0
[ -z "$PY" ] && ARBEIT=1
[ -x "$VENV/bin/python" ] || ARBEIT=1
cmp -s requirements.txt "$VENV/.requirements.txt" 2>/dev/null || ARBEIT=1
if [ "$(uname -s)" = "Linux" ] && command -v ldconfig >/dev/null 2>&1 \
        && ! ldconfig -p 2>/dev/null | grep -q 'libxcb-cursor\.so\.0'; then
    ARBEIT=1
fi
if [ "$ARBEIT" = "1" ]; then
    im_terminal_neu_starten "$@"
fi

if [ "${1:-}" = "menue" ]; then
    menue_eintragen
    shift
fi

if [ -z "$PY" ]; then
    if [ "$(uname -s)" = "Darwin" ]; then
        fehler "Python 3.10 oder neuer wurde nicht gefunden." \
               "Bitte von https://www.python.org/downloads/ installieren (oder: brew install python@3.13)."
    else
        fehler "Python 3.10 oder neuer wurde nicht gefunden." \
               "Bitte installieren:  sudo apt install python3 python3-venv"
    fi
fi

# Qt braucht unter Linux libxcb-cursor; fehlt sie, startet das Fenster nicht
if [ "$(uname -s)" = "Linux" ] && command -v ldconfig >/dev/null 2>&1 \
        && ! ldconfig -p 2>/dev/null | grep -q 'libxcb-cursor\.so\.0'; then
    fehler "Es fehlt die Bibliothek libxcb-cursor0 – ohne sie kann das Fenster nicht starten." \
           "Bitte einmal im Terminal eingeben (danach NIT-CAD neu starten):" \
           "    sudo apt install libxcb-cursor0"
fi

if [ ! -x "$VENV/bin/python" ]; then
    echo "Ersteinrichtung – bitte warten, das dauert ein paar Minuten ..."
    if ! "$PY" -m venv "$VENV"; then
        rm -rf "$VENV"
        fehler "Die Python-Umgebung konnte nicht angelegt werden." \
               "Unter Debian/Ubuntu fehlt oft das Paket python3-venv:" \
               "    sudo apt install python3-venv"
    fi
fi

# Ordner mit mitgelieferten Paketen: Angabe beim Aufruf, sonst "pakete" neben dem Skript,
# sonst der Ordner, der bei der letzten Einrichtung benutzt wurde
PAKETE="${NITCAD_PAKETE:-}"
[ -z "$PAKETE" ] && [ -d "pakete" ] && PAKETE="$HIER/pakete"
[ -z "$PAKETE" ] && [ -f "$VENV/.pakete" ] && PAKETE="$(cat "$VENV/.pakete")"
if [ -n "$PAKETE" ] && [ ! -d "$PAKETE" ]; then
    fehler "Den Paket-Ordner gibt es nicht:" "    $PAKETE"
fi

# Pakete beim ersten Start und nach jeder Änderung von requirements.txt installieren
if ! cmp -s requirements.txt "$VENV/.requirements.txt" 2>/dev/null; then
    if [ -n "$PAKETE" ]; then
        echo "Installiere die Pakete aus dem Ordner (ohne Internet):"
        echo "    $PAKETE"
        # in Teilen gelieferte Pakete zusammensetzen (in den Umgebungsordner, der Paket-Ordner bleibt unverändert)
        TEILE="$VENV/.pakete-teile"
        rm -rf "$TEILE"
        mkdir -p "$TEILE"
        for erster in "$PAKETE"/*.teil00; do
            [ -e "$erster" ] || continue
            name="$(basename "${erster%.teil00}")"
            echo "  setze zusammen: $name"
            if ! cat "${erster%.teil00}".teil[0-9][0-9] > "$TEILE/$name"; then
                fehler "Die Teile von $name ließen sich nicht zusammensetzen (Speicherplatz?)."
            fi
        done
        if "$VENV/bin/python" -m pip install --no-index --find-links "$PAKETE" --find-links "$TEILE" \
                -r requirements.txt; then
            cp requirements.txt "$VENV/.requirements.txt"
            printf '%s' "$PAKETE" > "$VENV/.pakete"
            rm -rf "$TEILE"
        else
            fehler "Die Pakete konnten nicht aus dem Ordner installiert werden." \
                   "Im Ordner fehlt ein Paket oder es passt nicht zu dieser Python-Version ($("$PY" -V 2>&1))." \
                   "Welches, steht oben in der Meldung von pip (\"No matching distribution found for …\")."
        fi
    else
        echo "Lade die Pakete aus dem Internet ..."
        "$VENV/bin/python" -m pip install --upgrade pip >/dev/null 2>&1
        if "$VENV/bin/python" -m pip install -r requirements.txt; then
            cp requirements.txt "$VENV/.requirements.txt"
        else
            fehler "Die Pakete konnten nicht aus dem Internet geladen werden." \
                   "Ist der Rechner online? Manche Schulnetze sperren den pip-Server (files.pythonhosted.org)." \
                   "Dann die Pakete als .whl-Dateien in den Ordner \"pakete\" neben start.sh legen" \
                   "und start.sh noch einmal starten."
        fi
    fi
    echo "Einrichtung fertig."
fi

if [ "${1:-}" = "debug" ]; then
    exec "$VENV/bin/python" app/main.py
fi
# Im eigens geöffneten Terminal: NIT-CAD lösen, damit das Terminal geschlossen werden darf
if [ "${NITCAD_IM_TERMINAL:-}" = "1" ]; then
    echo "NIT-CAD startet. Dieses Fenster schließt sich gleich."
    setsid nohup "$VENV/bin/python" app/main.py "$@" >/dev/null 2>&1 &
    sleep 3
    exit 0
fi
exec "$VENV/bin/python" app/main.py "$@"
