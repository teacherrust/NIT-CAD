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

# Meldungen auf Deutsch oder Englisch: NITCAD_LANG, sonst die Sprache des Systems (wie NIT-CAD selbst)
SPRACHE="${NITCAD_LANG:-${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}}"
[ -z "$SPRACHE" ] && [ "$(uname -s)" = "Darwin" ] && SPRACHE="$(defaults read -g AppleLocale 2>/dev/null)"
txt() {                                                     # txt "deutsch" "english"
    case "$SPRACHE" in
        de*) printf '%s\n' "$1" ;;
        *)   printf '%s\n' "$2" ;;
    esac
}

# eigener Ordner je Betriebssystem, damit ein gemeinsamer Ordner (USB-Stick, Netzlaufwerk)
# nicht mit der Windows-Umgebung (.venv) kollidiert
VENV=".venv-$(uname -s | tr '[:upper:]' '[:lower:]')"

# --- Gestartet per Klick (ohne Terminal)? Dann Einrichtung und Fehler in einem Terminalfenster zeigen. ---
im_terminal_neu_starten() {
    [ -t 1 ] && return 1                                    # läuft schon in einem Terminal
    [ "${NITCAD_IM_TERMINAL:-}" = "1" ] && return 1
    [ "$(uname -s)" = "Linux" ] || return 1                 # macOS: start.command läuft schon im Terminal
    [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ] || return 1   # ohne Bildschirm (ssh, Server) gibt es nichts zu öffnen
    # Die Variable steht im Befehl selbst: nicht jedes Terminalprogramm reicht die Umgebung weiter.
    local befehl=(env NITCAD_IM_TERMINAL=1 bash "$HIER/start.sh" "$@") t
    for t in gnome-terminal x-terminal-emulator konsole xfce4-terminal mate-terminal xterm; do
        command -v "$t" >/dev/null 2>&1 || continue
        case "$t" in
            gnome-terminal)               exec "$t" -- "${befehl[@]}" ;;
            xfce4-terminal|mate-terminal) exec "$t" -x "${befehl[@]}" ;;   # -e nähme den Befehl nur als einen Text
            *)                            exec "$t" -e "${befehl[@]}" ;;   # konsole, xterm, x-terminal-emulator
        esac
    done
    return 1
}

# Fehlt die Bibliothek libxcb-cursor? (nur Linux; ldconfig liegt unter Debian nicht im PATH normaler Benutzer)
xcb_cursor_fehlt() {
    [ "$(uname -s)" = "Linux" ] || return 1
    local ld p
    ld="$(command -v ldconfig 2>/dev/null)"
    for p in /sbin/ldconfig /usr/sbin/ldconfig; do
        [ -z "$ld" ] && [ -x "$p" ] && ld="$p"
    done
    [ -n "$ld" ] || return 1                                # nicht prüfbar: nicht abbrechen
    ! "$ld" -p 2>/dev/null | grep -q 'libxcb-cursor\.so\.0'
}

# Wayland-Sitzung? Dort kann Qt ohne libxcb-cursor direkt auf Wayland laufen.
wayland_sitzung() {
    [ "${XDG_SESSION_TYPE:-}" = "wayland" ] || [ -n "${WAYLAND_DISPLAY:-}" ]
}

# Läuft der Prozess noch? (ein beendeter, noch nicht abgeholter Prozess zählt nicht)
laeuft() {
    kill -0 "$1" 2>/dev/null && ! grep -qs '^State:[[:space:]]*Z' "/proc/$1/status"
}

# Fehler melden; im eigens geöffneten Terminal warten, damit man die Meldung lesen kann
fehler() {
    echo
    for zeile in "$@"; do echo "$zeile"; done
    if [ "${NITCAD_IM_TERMINAL:-}" = "1" ]; then
        echo
        read -r -p "$(txt "Zum Schließen Enter drücken ..." "Press Enter to close ...")" _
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
Comment=Design with AI – instantly in 3D
Comment[de]=Konstruieren mit KI – sofort in 3D
Exec=bash "$HIER/start.sh"
Path=$HIER
Icon=$HIER/app/icons/nitcad_256.png
Terminal=false
Categories=Education;Graphics;Engineering;
StartupWMClass=NIT-CAD
EOF
    chmod +x "$ziel/nit-cad.desktop" 2>/dev/null
    command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$ziel" >/dev/null 2>&1
    txt "NIT-CAD steht jetzt im App-Menü (Suche: NIT-CAD)." \
        "NIT-CAD is now in the app menu (search for: NIT-CAD)."
    txt "Wird der Ordner verschoben, einfach noch einmal  bash start.sh menue  ausführen." \
        "If you move the folder, simply run  bash start.sh menue  again."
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
xcb_cursor_fehlt && ! wayland_sitzung && ARBEIT=1        # unten folgt dann die Meldung mit dem Befehl
if [ "$ARBEIT" = "1" ]; then
    im_terminal_neu_starten "$@"
fi

if [ "${1:-}" = "menue" ]; then
    menue_eintragen
    shift
fi

if [ -z "$PY" ]; then
    if [ "$(uname -s)" = "Darwin" ]; then
        fehler "$(txt "Python 3.10 oder neuer wurde nicht gefunden." "Python 3.10 or newer was not found.")" \
               "$(txt "Bitte von https://www.python.org/downloads/ installieren (oder: brew install python@3.13)." \
                      "Please install it from https://www.python.org/downloads/ (or: brew install python@3.13).")"
    else
        fehler "$(txt "Python 3.10 oder neuer wurde nicht gefunden." "Python 3.10 or newer was not found.")" \
               "$(txt "Bitte installieren:" "Please install it:")  sudo apt install python3 python3-venv"
    fi
fi

# Qt braucht unter X11 libxcb-cursor; fehlt sie, startet das Fenster nicht.
# Unter Wayland geht es ohne: dann Qt direkt auf Wayland starten (X11 nur als Ersatz) und nur darauf hinweisen.
if xcb_cursor_fehlt; then
    if wayland_sitzung; then
        [ -z "${QT_QPA_PLATFORM:-}" ] && export QT_QPA_PLATFORM="wayland;xcb"
        txt "Hinweis: Die Bibliothek libxcb-cursor0 fehlt. NIT-CAD startet deshalb direkt unter Wayland." \
            "Note: The library libxcb-cursor0 is missing. NIT-CAD therefore starts directly on Wayland."
        txt "         Falls das Fenster nicht erscheint:  sudo apt install libxcb-cursor0" \
            "      If the window does not appear:  sudo apt install libxcb-cursor0"
    else
        fehler "$(txt "Es fehlt die Bibliothek libxcb-cursor0 – ohne sie kann das Fenster nicht starten." \
                      "The library libxcb-cursor0 is missing – the window cannot start without it.")" \
               "$(txt "Bitte einmal im Terminal eingeben (danach NIT-CAD neu starten):" \
                      "Please enter this once in a terminal (then start NIT-CAD again):")" \
               "    sudo apt install libxcb-cursor0" \
               "$(txt "Ohne Administratorrechte: die Schul-IT darum bitten." \
                      "Without administrator rights: ask your school's IT staff to do it.")"
    fi
fi

if [ ! -x "$VENV/bin/python" ]; then
    txt "Ersteinrichtung – bitte warten, das dauert ein paar Minuten ..." \
        "First-time setup – please wait, this takes a few minutes ..."
    if ! "$PY" -m venv "$VENV"; then
        rm -rf "$VENV"
        fehler "$(txt "Die Python-Umgebung konnte nicht angelegt werden." \
                      "The Python environment could not be created.")" \
               "$(txt "Unter Debian/Ubuntu fehlt oft das Paket python3-venv:" \
                      "On Debian/Ubuntu the package python3-venv is often missing:")" \
               "    sudo apt install python3-venv"
    fi
fi

# Ordner mit mitgelieferten Paketen: Angabe beim Aufruf, sonst "pakete" neben dem Skript,
# sonst der Ordner, der bei der letzten Einrichtung benutzt wurde
PAKETE="${NITCAD_PAKETE:-}"
[ -z "$PAKETE" ] && [ -d "pakete" ] && PAKETE="$HIER/pakete"
[ -z "$PAKETE" ] && [ -f "$VENV/.pakete" ] && PAKETE="$(cat "$VENV/.pakete")"
if [ -n "$PAKETE" ] && [ ! -d "$PAKETE" ]; then
    fehler "$(txt "Den Paket-Ordner gibt es nicht:" "The package folder does not exist:")" "    $PAKETE"
fi

# Pakete beim ersten Start und nach jeder Änderung von requirements.txt installieren
if ! cmp -s requirements.txt "$VENV/.requirements.txt" 2>/dev/null; then
    if [ -n "$PAKETE" ]; then
        txt "Installiere die Pakete aus dem Ordner (ohne Internet):" \
            "Installing the packages from the folder (without internet):"
        echo "    $PAKETE"
        # in Teilen gelieferte Pakete zusammensetzen (in den Umgebungsordner, der Paket-Ordner bleibt unverändert)
        TEILE="$VENV/.pakete-teile"
        rm -rf "$TEILE"
        mkdir -p "$TEILE"
        for erster in "$PAKETE"/*.teil00; do
            [ -e "$erster" ] || continue
            name="$(basename "${erster%.teil00}")"
            txt "  setze zusammen: $name" "  joining: $name"
            if ! cat "${erster%.teil00}".teil[0-9][0-9] > "$TEILE/$name"; then
                fehler "$(txt "Die Teile von $name ließen sich nicht zusammensetzen (Speicherplatz?)." \
                              "The parts of $name could not be joined (disk space?).")"
            fi
        done
        if "$VENV/bin/python" -m pip install --no-index --find-links "$PAKETE" --find-links "$TEILE" \
                -r requirements.txt; then
            cp requirements.txt "$VENV/.requirements.txt"
            printf '%s' "$PAKETE" > "$VENV/.pakete"
            rm -rf "$TEILE"
        else
            VERSION="$("$PY" -V 2>&1)"
            fehler "$(txt "Die Pakete konnten nicht aus dem Ordner installiert werden." \
                          "The packages could not be installed from the folder.")" \
                   "$(txt "Im Ordner fehlt ein Paket oder es passt nicht zu dieser Python-Version ($VERSION)." \
                          "A package is missing in the folder or does not fit this Python version ($VERSION).")" \
                   "$(txt "Welches, steht oben in der Meldung von pip (\"No matching distribution found for …\")." \
                          "The message from pip above says which one (\"No matching distribution found for …\").")"
        fi
    else
        txt "Lade die Pakete aus dem Internet ..." "Downloading the packages from the internet ..."
        "$VENV/bin/python" -m pip install --upgrade pip >/dev/null 2>&1
        if "$VENV/bin/python" -m pip install -r requirements.txt; then
            cp requirements.txt "$VENV/.requirements.txt"
        else
            fehler "$(txt "Die Pakete konnten nicht aus dem Internet geladen werden." \
                          "The packages could not be downloaded from the internet.")" \
                   "$(txt "Ist der Rechner online? Manche Schulnetze sperren den pip-Server (files.pythonhosted.org)." \
                          "Is the computer online? Some school networks block the pip server (files.pythonhosted.org).")" \
                   "$(txt "Dann die Pakete als .whl-Dateien in den Ordner \"pakete\" neben start.sh legen" \
                          "Then put the packages as .whl files into the folder \"pakete\" next to start.sh")" \
                   "$(txt "und start.sh noch einmal starten." "and run start.sh again.")"
        fi
    fi
    txt "Einrichtung fertig." "Setup finished."
fi

if [ "${1:-}" = "debug" ]; then
    exec "$VENV/bin/python" app/main.py
fi
# Im eigens geöffneten Terminal: NIT-CAD lösen, damit das Terminal geschlossen werden darf.
# Die Ausgaben gehen in eine Datei. Beendet sich NIT-CAD gleich wieder, bleibt das Terminal mit der Meldung offen.
if [ "${NITCAD_IM_TERMINAL:-}" = "1" ]; then
    LOG="$VENV/letzter-start.log"
    txt "NIT-CAD startet. Dieses Fenster schließt sich gleich." "NIT-CAD is starting. This window will close shortly."
    setsid nohup "$VENV/bin/python" app/main.py "$@" >"$LOG" 2>&1 </dev/null &
    PID=$!
    sleep 4
    laeuft "$PID" && exit 0
    wait "$PID"
    CODE=$?
    [ "$CODE" = "0" ] && exit 0
    echo
    txt "Die letzten Meldungen:" "The last messages:"
    tail -n 25 "$LOG"
    fehler "$(txt "NIT-CAD hat sich beim Start gleich wieder beendet (Fehlercode $CODE)." \
                  "NIT-CAD closed again right after starting (error code $CODE).")" \
           "$(txt "Alle Meldungen stehen in:" "All messages are in:")  $HIER/$LOG"
fi
exec "$VENV/bin/python" app/main.py "$@"
