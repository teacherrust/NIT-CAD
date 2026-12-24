**Anleitung:** [Übersicht](README.md) · Einrichtung · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [Onshape](onshape.md) · [FEM](fem.md) · [Aufgaben](aufgaben.md) ·
[Sicherheit](sicherheit.md) · [Lehrkräfte](lehrkraefte.md) · [English](en/einrichtung.md)

# Installation und Einrichtung

## Herunterladen

Auf der GitHub-Seite unter **[Releases](https://github.com/teacherrust/NIT-CAD/releases)** die neueste Version
wählen. Es gibt zwei Wege:

| Weg | Für wen | Was nötig ist |
|---|---|---|
| **Installer** `NIT-CAD-Setup-<version>.exe` | Windows, vor allem Schulrechner | nichts, Python ist enthalten |
| **Source code (zip)** | Windows, Linux, macOS, USB-Stick, Netzlaufwerk | Python (siehe unten) |

**Installer:** doppelklicken und wählen, ob NIT-CAD *nur für mich* (ohne Administratorrechte) oder *für alle
Benutzer* installiert wird. NIT-CAD steht danach im Startmenü. Für die Schul-IT siehe
[Installer für die Schul-IT](#installer-für-die-schul-it).

**Source code (zip):** Den Ordner an einen beliebigen Ort entpacken, auf die Festplatte, einen USB-Stick oder
ein Netzlaufwerk. Alternativ auf der Startseite **Code → Download ZIP**.

## Starten

Mit dem Installer: **NIT-CAD** im Startmenü. Aus dem ZIP-Ordner:

| System | Starter | Hinweis |
|---|---|---|
| Windows | `start.bat` doppelklicken | `start.bat debug` startet mit Konsolenfenster |
| Linux | im Terminal `bash start.sh` | einmal `bash start.sh menue`, dann steht NIT-CAD im App-Menü und startet per Klick |
| macOS | `start.command` im Finder doppelklicken | einmal im Terminal `chmod +x start.command start.sh` |

Beim allerersten Start und nach einem Update richtet das Skript die Python-Umgebung ein. Das dauert ein paar
Minuten; das Fenster dabei nicht schließen. Unter Windows bleibt es bei einem Fehler mit einer Meldung offen.
Jedes System
bekommt einen eigenen Umgebungsordner (`.venv` unter Windows, `.venv-linux`, `.venv-darwin`). Derselbe
NIT-CAD-Ordner kann also auf einem USB-Stick oder Netzlaufwerk von allen drei Systemen benutzt werden.

Unter Linux öffnet sich beim Start per Klick ein Terminalfenster, solange noch etwas einzurichten ist. Dort
stehen der Fortschritt und, falls etwas fehlt, der Befehl zum Nachinstallieren. Beendet sich NIT-CAD gleich
nach dem Start wieder, bleibt das Fenster mit den letzten Meldungen offen. Alle Meldungen stehen in
`.venv-linux/letzter-start.log`.

### Linux und macOS ohne Internet

Manche Schulnetze sperren den Download-Server von pip (`files.pythonhosted.org`). Dann die Python-Pakete
vorher auf einem anderen Rechner holen und mitbringen:

```bash
pip download -d pakete -r requirements.txt
```

Den Ordner `pakete` neben `start.sh` legen. `start.sh` installiert dann ohne Internet. Ein anderer Ort geht
auch: `NITCAD_PAKETE="/pfad/zu/pakete" bash start.sh`. Der Ordner wird gemerkt. Große Pakete dürfen in Teilen
vorliegen (`name.whl.teil00`, `name.whl.teil01`, …, z. B. mit `split -b 20M -d -a 2 name.whl name.whl.teil`),
`start.sh` setzt sie zusammen. Die Pakete müssen zum System und zur Python-Version passen: beim Holen dieselbe
Python-Version verwenden oder `--python-version` angeben.

## Voraussetzungen

- **Python** (nur für den ZIP-Ordner, der Installer bringt es mit):
  - Windows: Python 3.13 ([python.org](https://www.python.org/downloads/))
  - Linux und macOS: Python 3.10 oder neuer
- **Nur Linux, zusätzlich:**
  - unter Debian/Ubuntu das Paket `python3-venv`
  - fehlt `libxcb-cursor0`, startet das Fenster nicht:
    `sudo apt install python3-venv libxcb-cursor0`
- **Mindestens ein CAD-Programm.** Fehlende Programme lädt NIT-CAD auf Wunsch portabel herunter (siehe unten).

| Programm | Wofür | Hinweis |
|---|---|---|
| [FreeCAD](https://www.freecad.org) | Reiter FreeCAD, **FEM** in FreeCAD und SolidCraft | Version 1.0 oder neuer, getestet mit 1.1 und 26.3 |
| [SolidCraft](https://solidcraft.io) | Reiter SolidCraft | ab 0.61 |
| [PythonSCAD](https://pythonscad.org) | Reiter PythonSCAD | |
| [Onshape](https://www.onshape.com)-Konto | Reiter Onshape | API-Schlüssel nötig (siehe unten) |

Grau geschriebene Reiter sind auf diesem Rechner nicht verfügbar. Der Tooltip des Reiters sagt, was fehlt.

## CAD-Programme finden und portable Versionen

NIT-CAD sucht jedes Programm in dieser Reihenfolge:

1. Pfad aus **⚙ Optionen** (falls eingetragen)
2. **installiert** auf dem Rechner:
   - Windows: Programme-Ordner oder Benutzerinstallation
   - macOS: `/Applications`
   - Linux: Programmpfad, Snap oder `/opt`
3. **portable Version** im Ordner `tools` neben NIT-CAD (`tools/freecad`, `tools/solidcraft`, `tools/pythonscad`)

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

> **Tipp für die Schule:** Den Ordner `tools` einmal füllen und mit NIT-CAD auf alle Rechner kopieren. Dann muss
> nichts mehr geladen werden. Ist der Programmordner schreibgeschützt (Netzlaufwerk), landen Downloads im
> Benutzerordner.

## Optionen

Unter **⚙ Optionen** (links unten):

- **KI-Chat-Adresse**: vorgegeben ist `https://app.ais-chat.schule`. Die Knöpfe daneben tragen mit einem Klick
  eine fertige Adresse ein: **AIS.chat** oder **fobizz**, der Schüler-Login von fobizz
  (`https://app.fobizz.com/go`). Dort geben die Lernenden den Code aus dem KI-Klassenraum der Lehrkraft ein.
  Jede andere Adresse geht auch. Die Anmeldung im Chat bleibt gespeichert.
- **Sprache / Language**: *Automatisch* folgt der Sprache des Betriebssystems (Deutsch, sonst Englisch). *Deutsch* und
  *English* legen die Sprache fest. Nach dem Umstellen startet NIT-CAD neu. Umgestellt werden Oberfläche, Anleitung,
  Beispiele, Aufgaben, Start-Anweisungen und Dialogpartner-Vorlagen. Eigener Code und der Verlauf bleiben, wie sie sind.
- **Programmpfade**: Leer lassen heißt, NIT-CAD sucht selbst.
- **Arbeitsordner**: Leer bedeutet `Dokumente\NIT-CAD`.
- **Darstellung**: *Automatisch* folgt dem Hell- oder Dunkelmodus von Windows (bzw. macOS und Linux), *Hell* und *Dunkel* legen die Farben fest. Im Dunkelmodus dunkelt NIT-CAD auch den KI-Chat und andere Webseiten ab. Ist dabei etwas schlecht lesbar, das Häkchen dafür entfernen.
- **Schrift im Code**: für den Beamer sind 16 bis 20 Punkt gut lesbar. Schneller geht es mit Strg + Mausrad über dem Code.
- **FEM-Farben**: *Regenbogen* (blau bis rot) oder *Viridis* (violett bis gelb), das auch bei Rot-Grün-Schwäche eindeutig
  ist.
- **Updates**: siehe [Updates](#updates).
- **Sicherheit**: siehe [Sicherheit](sicherheit.md).
- **Onshape**: siehe unten.

## Updates

NIT-CAD schaut beim Start höchstens einmal am Tag auf GitHub nach, ob es eine neue Version gibt. Unter
**⚙ Optionen → Updates** gibt es drei Einstellungen:

| Einstellung | Was passiert |
|---|---|
| *Neue Version melden und fragen* (Voreinstellung) | Ein Fenster nennt die neue Version, mit Link „Was ist neu?“. Mit **Jetzt aktualisieren** lädt NIT-CAD sie, spielt sie ein und startet neu. |
| *Automatisch laden und beim Schließen einspielen* | NIT-CAD lädt die neue Version im Hintergrund und spielt sie beim Schließen ein. Der Unterricht wird nicht unterbrochen. |
| *Nicht nach Updates suchen* | keine Suche. **⚙ Optionen → Updates → Jetzt suchen** geht trotzdem. |

Wie das Update eingespielt wird, hängt davon ab, wie NIT-CAD auf den Rechner kam:

- **Installer, nur für mich:** Der neue Installer läuft still durch. Administratorrechte braucht es nicht.
- **Installer, für alle Benutzer:** Das braucht Administratorrechte. In Schulen übernimmt das die Schul-IT.
- **ZIP-Ordner:** Die Programmdateien werden ersetzt. Einstellungen, Verlauf, `tools` und die Python-Umgebung
  bleiben. Der alte Stand wird vorher in den Benutzerordner gesichert (`update-sicherung`).
- **MSI oder opsi:** NIT-CAD sucht nicht selbst nach Updates. Neue Versionen verteilt die Schul-IT.
- **Mit git geholt:** NIT-CAD meldet die neue Version nur. Aktualisieren mit `git pull`, damit eigene Änderungen
  nicht verloren gehen.

## Installer für die Schul-IT

Unter [Releases](https://github.com/teacherrust/NIT-CAD/releases) hängen ab Version 1.6 an jeder Version drei Pakete für
Windows, jeweils mit Prüfsumme (`.sha256`). Der Inhalt ist derselbe:

| Datei | Für wen? |
|---|---|
| `NIT-CAD-Setup-<version>.exe` | einzelne Rechner, mit oder ohne Administratorrechte, auch still |
| `NIT-CAD-<version>.msi` | Softwareverteilung mit MSI, zum Beispiel Gruppenrichtlinien, Intune oder baramundi |
| `nit-cad_<version>-1.opsi` | Schulen mit [opsi](https://opsi.org) |

### Setup-Datei

Die Setup-Datei kennt die üblichen Schalter von Inno Setup und lässt sich still verteilen:

```
NIT-CAD-Setup-<version>.exe /VERYSILENT /ALLUSERS /NORESTART
```

| Schalter | Bedeutung |
|---|---|
| `/ALLUSERS` | für alle Benutzer nach `C:\Program Files\NIT-CAD` (Administratorrechte nötig) |
| `/CURRENTUSER` | nur für das angemeldete Konto nach `%LOCALAPPDATA%\Programs\NIT-CAD`, ohne Administratorrechte |
| `/DIR="…"` | anderer Programmordner |
| `/TASKS="desktopicon"` | zusätzlich ein Symbol auf dem Desktop |
| `/VERTEILT=1` | NIT-CAD sucht nicht selbst nach Updates, weil die Schul-IT sie verteilt |

Deinstallieren: über *Apps* in den Windows-Einstellungen oder still mit
`"C:\Program Files\NIT-CAD\unins000.exe" /VERYSILENT`. Ein neuer Installer ersetzt die alte Version.

### MSI

```
msiexec /i NIT-CAD-<version>.msi /qn /norestart
```

Das MSI installiert immer für alle Benutzer nach `C:\Program Files\NIT-CAD`. `DESKTOPICON=1` legt ein Symbol auf den
Desktop (bei jedem Update wieder angeben), `INSTALLFOLDER="…"` wählt einen anderen Ordner. Eine neue Version ersetzt die
alte. Entfernen: `msiexec /x NIT-CAD-<version>.msi /qn`.

Setup-Datei und MSI vertragen sich nicht auf demselben Rechner: Ist NIT-CAD schon mit der Setup-Datei für alle Benutzer
installiert, bricht das MSI ab (Fehler 1603). Dann zuerst die alte Installation entfernen.

### opsi

Das Paket auf dem opsi-Server einspielen, zum Beispiel mit `opsi-cli package install nit-cad_<version>-1.opsi` (älter:
`opsi-package-manager -i …`). Danach lässt sich das Produkt `nit-cad` auf den Clients installieren und entfernen. Die
Eigenschaft `desktopicon` (`ja` oder `nein`) steuert das Symbol auf dem Desktop. Liegt im Ordner des Produkts auf dem Server
(`/var/lib/opsi/depot/nit-cad/`) eine `config.json`, kommt sie bei jeder Installation als Vorgabe mit auf den Rechner.

> Das opsi-Paket ist neu und noch nicht an einer Schule erprobt. Rückmeldungen bitte als
> [Issue](https://github.com/teacherrust/NIT-CAD/issues).

### Vorgaben der Schule

**Vorgaben für alle Benutzer:** Eine Datei `config.json` neben `NIT-CAD.exe` legt die Voreinstellungen für alle
Benutzer des Rechners fest. Was jemand selbst unter ⚙ Optionen ändert, geht vor. Beispiel:

```json
{
  "chat_url": "https://app.ais-chat.schule",
  "updates": "aus",
  "freecad_path": "C:\\Program Files\\FreeCAD 1.1\\bin\\freecadcmd.exe",
  "slicer": "flashprint"
}
```

Mögliche Einträge (wie unter [Optionen](#optionen)): `language` (`auto`, `de`, `en`), `chat_url`, `pythonscad_path`,
`freecad_path`, `solidcraft_path`, `work_dir`, `theme` (`auto`, `light`, `dark`), `updates` (`fragen`, `automatisch`, `aus`), `code_schrift` (Punkt), `fem_farben` (`regenbogen`, `viridis`), `python_auto_run`, `solidcraft_allow_files`, `software_webgl`.
Die Umgebungsvariable `NITCAD_LANG` (`de` oder `en`) geht vor `language`.
Updates verteilt die Schul-IT dann selbst mit dem jeweils neuen Installer.

**3D-Drucker der Schule:** `"druckbett": [250, 210, 220]` gibt Breite, Tiefe und Höhe in mm für den Druck-Check vor. Dann
muss niemand den Drucker auswählen. Dazu passen `druck_material` (`PLA`, `PETG`, `ABS`, `ASA`, `TPU`) und `druck_fuellung`
(Prozent). `"druckcheck": false` schaltet die Prüfung vor dem Slicer ab.

**Slicer für den 3D-Drucker der Schule:** `slicer` legt fest, welcher Slicer am Knopf 🖨 voreingestellt ist. Leer
heißt: der erste gefundene. Möglich sind `prusaslicer`, `cura`, `bambustudio`, `orcaslicer`, `crealityprint`,
`flashprint`, `orcaflashforge`, `crealityslicer`, `anycubic`, `elegooslicer`, `qidistudio`, `snapmakerorca`,
`luban`, `superslicer`, `ideamaker`, `simplify3d`, `mattercontrol`, `chitubox`, `lychee`, außerdem `system` (das
Standardprogramm für STL-Dateien) und `eigenes` (das Programm aus `slicer_path`, z. B.
`"slicer_path": "D:\\Programme\\MeinSlicer\\slicer.exe"`). NIT-CAD sucht die Slicer in der Liste der installierten
Programme und an den üblichen Orten (`C:\Program Files`, `%LOCALAPPDATA%\Programs`; macOS: `/Applications`;
Linux: Befehle, Flatpak und AppImages).

**Portable CAD-Programme** für alle: einen Ordner `tools` neben `NIT-CAD.exe` anlegen und dort hineinkopieren,
was ❓ Hilfe → CAD-Programme auf einem Rechner geladen hat (aus `%LOCALAPPDATA%\NIT-CAD\NIT-CAD\tools`).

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
| Strg+1 … Strg+4 | Reiter FreeCAD / SolidCraft / PythonSCAD / Onshape |
| Strg+Umschalt+V | Code aus der Zwischenablage einfügen (wie 📋 Einfügen über dem Code) |
| Strg+Z / Strg+Y | im Code: zurück / vor (wie ↶ Zurück und ↷ Vor über dem Code) |
| Strg+L | im Browser: in die Adresszeile |
| Strg+S / Strg+O / Strg+N | speichern / öffnen / neu |
| Strg + Mausrad (über dem Code), Strg+Plus / Strg+Minus | Schrift im Code größer / kleiner |
| Strg+0 | Schrift im Code wieder normal |

Unter macOS gilt ⌘ statt Strg.

## Ordner

- `Dokumente\NIT-CAD\verlauf`: alle Versionen mit Vorschaubildern
- `Dokumente\NIT-CAD\FreeCAD`, `…\SolidCraft`: Dateien, die mit „In … öffnen“ geöffnet wurden
- `Dokumente\NIT-CAD\FEM`: FEM-Analysen, die mit „FEM in FreeCAD öffnen“ geöffnet wurden
- `Dokumente\NIT-CAD\downloads`: Downloads aus dem Chat. Code-Dateien werden automatisch geöffnet.
- `Dokumente\NIT-CAD\Abgaben`: Abgabe-Pakete
- `Dokumente\NIT-CAD\3D-Druck`: Modelle, die mit dem Knopf 🖨 an den Slicer gegeben wurden
- `Dokumente\NIT-CAD\Laser`: Zeichnungen für den Lasercutter (SVG, DXF)
- `tools\`: portable CAD-Programme (neben `start.bat`; mit dem Installer im Benutzerordner)
- `config.json`: die Einstellungen (neben `start.bat`; mit dem Installer im Benutzerordner)
- Benutzerdaten (Browser-Profil mit Chat-Anmeldung, temporäre Dateien, `onshape.json`, Sicherung vor einem Update):
  - Windows: `%LOCALAPPDATA%\NIT-CAD\NIT-CAD`
  - macOS: `~/Library/Application Support/NIT-CAD/NIT-CAD`
  - Linux: `~/.local/share/NIT-CAD/NIT-CAD`

**Umstieg von der „CAD-Werkbank“** (früherer Name): Beim ersten Start übernimmt NIT-CAD einmalig die
Einstellungen, die Chat-Anmeldung, die Onshape-Daten und den Ordner `Dokumente\CAD-Werkbank`. Die alten
Programmdaten bleiben als Sicherung liegen.

## Wenn etwas nicht geht

**❓ Hilfe → 🐞 Problem melden** stellt Version, System und Fehlermeldung zusammen, zum Kopieren oder als ausgefülltes Issue
auf GitHub. Namen, Ordner und Schlüssel entfernt NIT-CAD vorher. Verschickt wird nichts von selbst.

| Problem | Lösung |
|---|---|
| Die 3D-Ansicht bleibt leer | In `config.json` den Eintrag `"software_webgl": true` setzen. Die Ansicht läuft dann ohne Grafiktreiber, dafür langsamer. |
| Ein Reiter ist grau | Das Programm fehlt: **❓ Hilfe → CAD-Programme** → portable Version laden oder Pfad unter ⚙ eintragen. |
| FEM: „Das Vernetzen dauert zu lange“ | Netz „grob“ wählen oder sehr kleine Details (Schrift) für die Rechnung weglassen. |
| FEM: „nicht ausreichend eingespannt“ | Weitere Flächen einspannen, damit sich das Teil nicht frei bewegen kann. |
| KI-Chat zeigt nur noch „Es ist leider ein Fehler aufgetreten“ (auch nach Neuladen) | Der gespeicherte Chat enthält einen Codeblock, an dem die Anzeige von AIS.chat abstürzt. Oben im Chat auf **🧹** (Chat zurücksetzen) klicken und neu anmelden: Das löscht Anmeldung und Speicher der Chat-Seite. Mit einem Klassen-Code ist man danach ein neuer Schüler mit einem neuen Chat; andere Seiten im eingebauten Browser bleiben angemeldet. NIT-CAD setzt eingefügten Code inzwischen selbst in einen passenden Codeblock. |
| Onshape: „Schlüssel ungültig“ | Schlüssel unter ⚙ Optionen neu eintragen, Rechte Lesen/Schreiben/Löschen prüfen. |
| Windows: „No module named pip“ beim Start | Die Ersteinrichtung wurde abgebrochen. Neuere Versionen von `start.bat` reparieren das selbst. Sonst den Ordner `.venv` im NIT-CAD-Ordner löschen und `start.bat` noch einmal starten. |
| Linux: Fenster startet nicht | `sudo apt install libxcb-cursor0` (`start.sh` prüft das und zeigt den Befehl; unter Wayland startet NIT-CAD auch ohne). Weitere Meldungen: `.venv-linux/letzter-start.log` |
| Linux/macOS: „Die Pakete konnten nicht aus dem Internet geladen werden“ | Schulnetz sperrt pip: Pakete mitbringen, siehe [ohne Internet](#linux-und-macos-ohne-internet). |
