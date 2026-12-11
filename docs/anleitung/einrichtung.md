**Anleitung:** [Übersicht](README.md) · Einrichtung · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [OpenSCAD](openscad.md) · [Onshape](onshape.md) · [FEM](fem.md) ·
[Sicherheit](sicherheit.md) · [Lehrkräfte](lehrkraefte.md)

# Installation und Einrichtung

## Herunterladen

Auf der GitHub-Seite unter **Releases** die neueste Version wählen und **Source code (zip)** herunterladen.
Alternativ auf der Startseite **Code → Download ZIP**. Den Ordner an einen beliebigen Ort entpacken: auf die
Festplatte, einen USB-Stick oder ein Netzlaufwerk.

## Starten

| System | Starter | Hinweis |
|---|---|---|
| Windows | `start.bat` doppelklicken | `start.bat debug` startet mit Konsolenfenster |
| Linux | im Terminal `bash start.sh` | einmal `chmod +x start.sh`, dann auch per Doppelklick |
| macOS | `start.command` im Finder doppelklicken | einmal im Terminal `chmod +x start.command start.sh` |

Beim allerersten Start richtet das Skript die Python-Umgebung ein. Das dauert ein paar Minuten. Jedes System
bekommt einen eigenen Umgebungsordner (`.venv` unter Windows, `.venv-linux`, `.venv-darwin`). Derselbe
NIT-CAD-Ordner kann also auf einem USB-Stick oder Netzlaufwerk von allen drei Systemen benutzt werden.

## Voraussetzungen

- **Python:**
  - Windows: Python 3.13 ([python.org](https://www.python.org/downloads/))
  - Linux und macOS: Python 3.10 oder neuer
- **Nur Linux, zusätzlich:**
  - unter Debian/Ubuntu das Paket `python3-venv`
  - fehlt `libxcb-cursor0`, startet das Fenster nicht:
    `sudo apt install python3-venv libxcb-cursor0`
- **Mindestens ein CAD-Programm.** Fehlende Programme lädt NIT-CAD auf Wunsch portabel herunter (siehe unten).

| Programm | Wofür | Hinweis |
|---|---|---|
| [FreeCAD](https://www.freecad.org) | Reiter FreeCAD, **FEM** in FreeCAD und SolidCraft | Version 1.0 oder neuer, getestet mit 1.1 |
| [SolidCraft](https://solidcraft.io) | Reiter SolidCraft | ab 0.61 |
| [PythonSCAD](https://pythonscad.org) | Reiter PythonSCAD, rechnet auch OpenSCAD-Code | viel schneller als OpenSCAD 2021 |
| [OpenSCAD](https://openscad.org) | Reiter OpenSCAD | |
| [Onshape](https://www.onshape.com)-Konto | Reiter Onshape | API-Schlüssel nötig (siehe unten) |

Grau geschriebene Reiter sind auf diesem Rechner nicht verfügbar. Der Tooltip des Reiters sagt, was fehlt.

## CAD-Programme finden und portable Versionen

NIT-CAD sucht jedes Programm in dieser Reihenfolge:

1. Pfad aus **⚙ Optionen** (falls eingetragen)
2. **installiert** auf dem Rechner:
   - Windows: Programme-Ordner oder Benutzerinstallation
   - macOS: `/Applications`
   - Linux: Programmpfad, Snap oder `/opt`
3. **portable Version** im Ordner `tools` neben NIT-CAD (`tools/freecad`, `tools/solidcraft`, `tools/pythonscad`,
   `tools/openscad`)

Fehlt ein Programm, bietet NIT-CAD beim Start **einmalig** an, eine portable Version herunterzuladen:

- keine Installation, keine Administratorrechte
- direkt von den offiziellen GitHub-Seiten der Projekte
- die Prüfsumme wird kontrolliert

Später geht das jederzeit über **❓ Hilfe → CAD-Programme**. Dort stehen auch:

- welches Programm gefunden wurde und woher (installiert oder portabel)
- **Neu suchen**, z. B. nach einer Installation
- ein Link zur offiziellen Webseite für eine normale Installation

| Programm | Windows | Linux | macOS | Größe ca. |
|---|---|---|---|---|
| FreeCAD | .7z | AppImage (wird entpackt) | .dmg | 360–770 MB, entpackt deutlich mehr |
| SolidCraft | portable .zip | .tar.gz | .dmg | 130–190 MB, entpackt etwa 530 MB |
| PythonSCAD | .zip | AppImage (wird entpackt) | .dmg | 110–150 MB |
| OpenSCAD | .zip | AppImage (wird entpackt) | .dmg | 80 MB |

Für OpenSCAD lädt NIT-CAD die neueste Testversion (2026.x). Sie rechnet mit Manifold und ist damit viel
schneller als die letzte fertige Version von 2021.

> **Tipp für die Schule:** Den Ordner `tools` einmal füllen und mit NIT-CAD auf alle Rechner kopieren. Dann muss
> nichts mehr geladen werden. Ist der Programmordner schreibgeschützt (Netzlaufwerk), landen Downloads im
> Benutzerordner.

## Optionen

Unter **⚙ Optionen** (links unten):

- **KI-Chat-Adresse**: vorgegeben ist `https://app.ais-chat.schule`. Die Anmeldung im Chat bleibt gespeichert.
- **Programmpfade**: Leer lassen heißt, NIT-CAD sucht selbst.
- **Arbeitsordner**: Leer bedeutet `Dokumente\NIT-CAD`.
- **Darstellung**: *Automatisch* folgt dem Hell- oder Dunkelmodus von Windows (bzw. macOS und Linux), *Hell* und *Dunkel* legen die Farben fest. Im Dunkelmodus dunkelt NIT-CAD auch den KI-Chat und andere Webseiten ab. Ist dabei etwas schlecht lesbar, das Häkchen dafür entfernen.
- **Sicherheit**: siehe [Sicherheit](sicherheit.md).
- **Onshape**: siehe unten.

## Onshape-API-Schlüssel

Nur für den Reiter Onshape und das Senden nach Onshape nötig.

1. In Onshape anmelden, dann auf [dev-portal.onshape.com/keys](https://dev-portal.onshape.com/keys) einen
   API-Schlüssel erzeugen. Rechte: Lesen, Schreiben, Löschen.
2. In NIT-CAD unter **⚙ Optionen → Onshape** den Access Key und den Secret Key eintragen.
3. **Verbindung testen** klicken (kostet 1 Aufruf).

Die Schlüssel werden geschützt gespeichert:

- Windows: verschlüsselt, nur derselbe Benutzer kann sie wieder lesen
- macOS: im Schlüsselbund
- Linux: im Schlüsselbund, falls vorhanden, sonst in einer nur für den Benutzer lesbaren Datei

> Den Schlüssel nie in einen Chat oder eine E-Mail kopieren. Ist das doch passiert, den Schlüssel im
> Developer-Portal löschen und einen neuen anlegen.

## Tasten

| Taste | Wirkung |
|---|---|
| F5 / Strg+Enter | berechnen bzw. freigegebenen Code ausführen |
| Esc | Berechnung abbrechen |
| Strg+1 … Strg+5 | Reiter FreeCAD / SolidCraft / PythonSCAD / OpenSCAD / Onshape |
| Strg+Umschalt+V | Code aus der Zwischenablage einfügen |
| Strg+L | im Browser: in die Adresszeile |
| Strg+S / Strg+O / Strg+N | speichern / öffnen / neu |

Unter macOS gilt ⌘ statt Strg.

## Ordner

- `Dokumente\NIT-CAD\verlauf`: alle Versionen mit Vorschaubildern
- `Dokumente\NIT-CAD\FreeCAD`, `…\SolidCraft`: Dateien, die mit „In … öffnen“ geöffnet wurden
- `Dokumente\NIT-CAD\FEM`: FEM-Analysen, die mit „FEM in FreeCAD öffnen“ geöffnet wurden
- `Dokumente\NIT-CAD\downloads`: Downloads aus dem Chat. Code-Dateien werden automatisch geöffnet.
- `tools\`: portable CAD-Programme (neben `start.bat`)
- Benutzerdaten (Browser-Profil mit Chat-Anmeldung, temporäre Dateien, `onshape.json`):
  - Windows: `%LOCALAPPDATA%\NIT-CAD\NIT-CAD`
  - macOS: `~/Library/Application Support/NIT-CAD/NIT-CAD`
  - Linux: `~/.local/share/NIT-CAD/NIT-CAD`

**Umstieg von der „CAD-Werkbank“** (früherer Name): Beim ersten Start übernimmt NIT-CAD einmalig die
Einstellungen, die Chat-Anmeldung, die Onshape-Daten und den Ordner `Dokumente\CAD-Werkbank`. Die alten
Programmdaten bleiben als Sicherung liegen.

## Wenn etwas nicht geht

| Problem | Lösung |
|---|---|
| Die 3D-Ansicht bleibt leer | In `config.json` den Eintrag `"software_webgl": true` setzen. Die Ansicht läuft dann ohne Grafiktreiber, dafür langsamer. |
| Ein Reiter ist grau | Das Programm fehlt: **❓ Hilfe → CAD-Programme** → portable Version laden oder Pfad unter ⚙ eintragen. |
| FEM: „Das Vernetzen dauert zu lange“ | Netz „grob“ wählen oder sehr kleine Details (Schrift) für die Rechnung weglassen. |
| FEM: „nicht ausreichend eingespannt“ | Weitere Flächen einspannen, damit sich das Teil nicht frei bewegen kann. |
| Onshape: „Schlüssel ungültig“ | Schlüssel unter ⚙ Optionen neu eintragen, Rechte Lesen/Schreiben/Löschen prüfen. |
| Linux: Fenster startet nicht | `sudo apt install libxcb-cursor0` |
