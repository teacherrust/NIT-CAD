![NIT-CAD – Konstruieren mit KI, sofort in 3D](docs/banner.png)

# NIT-CAD

**Konstruieren mit KI – sofort in 3D.** Eine Desktop-App für den Unterricht (NwT, Technik, Informatik, ab
Klasse 7): Links stehen echte CAD-Programme mit 3D-Ansicht, rechts der KI-Chat (z. B. AIS.chat). Die
Schülerinnen und Schüler beschreiben ihr Bauteil. Die KI schreibt den Code, und NIT-CAD rechnet ihn sofort zu
einem 3D-Körper. Maße ändert man mit Schiebereglern. Das Ergebnis lässt sich als STL drucken, als STEP
weitergeben oder in der Oberstufe mit der **Finite-Elemente-Methode (FEM)** auf Festigkeit prüfen.

![Das Fenster von NIT-CAD](docs/bild_fenster.png)

## Was NIT-CAD kann

| Reiter | Sprache | Rechnet auf | Ergebnis | FEM |
|---|---|---|---|---|
| **FreeCAD** | FreeCAD-Python-Skript (Arbeitsbereich Part) | diesem PC (FreeCAD ohne Oberfläche) | STL, **STEP**, FreeCAD-Datei | ✔ |
| **SolidCraft** | JSON-Befehlsliste (Parameter, Skizze, Extrusion …) | diesem PC (SolidCraft ohne Oberfläche) | STL, **STEP**, 3MF, SolidCraft-Design | ✔ |
| **PythonSCAD** | Python mit `from openscad import *` | diesem PC (PythonSCAD) | STL, 3MF | – |
| **OpenSCAD** | OpenSCAD (`.scad`) | diesem PC (PythonSCAD oder OpenSCAD) | STL, 3MF | – |
| **Onshape** | FeatureScript | Onshape-Server (API-Schlüssel) | Feature im Onshape-Dokument, STL | – |

- **Leiste ganz links:** 💬 **KI-Chat**, 🌐 **Browser** mit Adresszeile, 📖 **Anleitung**. Ein zweiter Klick
  blendet die rechte Seite aus. Darunter 🎓 Lehrkräfte, ❓ Hilfe und ⚙ Optionen.
- **Code aus dem Chat** landet mit einem Klick (▶ In CAD übernehmen) im passenden Reiter. NIT-CAD erkennt die
  Sprache am Code.
- **Bebilderte Anleitung** für jeden Reiter, mit einem durchgehenden Beispiel: dem Einkaufswagenchip als
  Schlüsselanhänger. Jedes Beispiel lässt sich mit einem Klick laden.
- **FEM für die Oberstufe:** Einspannung und Kraft anklicken, Werkstoff wählen, rechnen. Das Ergebnis sind
  farbige Spannungen, Verformung und Sicherheit. Gerechnet wird lokal mit FreeCAD (Gmsh + CalculiX).
  → [FEM-Beschreibung](docs/FEM.md)
- **Sicherheit:** Python-Code aus dem Chat läuft erst nach Freigabe. Verdächtige Befehle werden markiert
  (siehe [Sicherheit](#sicherheit)).
- **Verlauf** mit Vorschaubildern, **Parameter-Regler** aus Kommentaren im Code, Fehlermeldungen per Klick an
  den Chat.

![FEM am Einkaufswagenchip](docs/bild_fem.png)

## Starten

| System | Starter | Hinweis |
|---|---|---|
| Windows | `start.bat` doppelklicken | `start.bat debug` startet mit Konsolenfenster |
| Linux | im Terminal `bash start.sh` | einmal `chmod +x start.sh`, dann auch per Doppelklick |
| macOS | `start.command` im Finder doppelklicken | einmal im Terminal `chmod +x start.command start.sh` |

Beim allerersten Start richtet das Skript die Python-Umgebung ein. Das dauert ein paar Minuten. Jedes
System bekommt einen eigenen Umgebungsordner (`.venv` unter Windows, `.venv-linux`, `.venv-darwin`).
Derselbe NIT-CAD-Ordner kann also auf einem USB-Stick oder Netzlaufwerk von allen drei Systemen benutzt
werden.

**Voraussetzungen:**

- **Python:**
  - Windows: Python 3.13
  - Linux und macOS: Python 3.10 oder neuer
- **Nur Linux, zusätzlich:**
  - unter Debian/Ubuntu das Paket `python3-venv`
  - fehlt dem Fenster `libxcb-cursor0`, startet es nicht (`sudo apt install python3-venv libxcb-cursor0`)
- **Mindestens eines davon** (fehlende Programme lädt NIT-CAD auf Wunsch portabel herunter):
  - FreeCAD 1.0 oder neuer (für FEM nötig, getestet mit 1.1)
  - SolidCraft (ab 0.61)
  - PythonSCAD (rechnet auch `.scad` und ist viel schneller als OpenSCAD 2021)
  - OpenSCAD
  - ein Onshape-API-Schlüssel

Grau geschriebene Reiter sind auf diesem Rechner nicht verfügbar. Der Tooltip des Reiters sagt, was fehlt.

## CAD-Programme finden und portable Versionen

NIT-CAD sucht jedes Programm in dieser Reihenfolge:

1. Pfad aus ⚙ **Optionen** (falls eingetragen)
2. **installiert** auf dem Rechner:
   - Windows: Programme-Ordner oder Benutzerinstallation
   - macOS: `/Applications`
   - Linux: Programmpfad, Snap oder `/opt`
3. **portable Version** im Ordner `tools` neben NIT-CAD (`tools/freecad`, `tools/solidcraft`,
   `tools/pythonscad`, `tools/openscad`)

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

**Tipp für die Schule:** Den Ordner `tools` einmal füllen und mit NIT-CAD auf alle Rechner kopieren. Dann
muss nichts mehr geladen werden. Ist der Programmordner schreibgeschützt (Netzlaufwerk), landen Downloads im
Benutzerordner.

## Einmal einrichten

Unter ⚙ **Optionen**:

- **KI-Chat-Adresse** (vorgegeben: `https://app.ais-chat.schule`). Die Anmeldung im Chat bleibt gespeichert.
- **Sicherheit** (siehe unten): Python-Code automatisch ausführen; SolidCraft-Dateibefehle erlauben.
  Beides ist ab Werk aus.
- **Onshape** (nur für den Reiter Onshape):
  1. In Onshape anmelden, dann auf `dev-portal.onshape.com/keys` einen API-Schlüssel erzeugen. Rechte: Lesen,
     Schreiben, Löschen.
  2. Access Key und Secret Key eintragen.
  3. Auf **Verbindung testen** klicken (kostet 1 Aufruf).

  Die Schlüssel werden geschützt gespeichert:
  - Windows: verschlüsselt, nur derselbe Benutzer kann sie wieder lesen
  - macOS: im Schlüsselbund
  - Linux: im Schlüsselbund, falls vorhanden, sonst in einer nur für den Benutzer lesbaren Datei

## Ablauf für die Schülerinnen und Schüler

Die ausführliche, bebilderte Anleitung steht in NIT-CAD unter 📖 **Anleitung**
(Dateien: [`app/anleitung`](app/anleitung)). Kurz:

1. Den passenden Reiter wählen (oder Strg+1 … Strg+5).
2. **💬 An Chat → Start-Anweisung für …** wählen und im Chat absenden. Das ist nicht nötig, wenn die Lehrkraft
   einen fertigen Dialogpartner geteilt hat (siehe unten).
3. Das Bauteil im Chat beschreiben.
4. Den Code übernehmen, auf einem von zwei Wegen:
   - am Codeblock auf **▶ In CAD übernehmen** klicken, oder
   - den Code im Chat kopieren. Bei aktiver *Auto-Übernahme* erscheint er sofort.
5. FreeCAD und PythonSCAD: Den Code durchsehen und in der gelben Leiste auf **▶ Ausführen** klicken.
6. Schnell anpassen:
   - Reiter **Parameter**: Regler verschieben.
   - Oder direkt im Code ändern und **F5** drücken.
7. Bei einem Fehler: **Fehler an Chat senden** und im Chat absenden.
8. **📁 Datei → STL exportieren** liefert die Datei für den 3D-Druck.

Jede erfolgreich berechnete Fassung landet mit Vorschaubild im **Verlauf** des Reiters. Ein Doppelklick holt
sie zurück.

### Besonderheiten FreeCAD

- Das Skript läuft in FreeCAD ohne Oberfläche, in 2–4 Sekunden.
- Vorgesehen ist der Arbeitsbereich *Part*: `Part.makeBox`, `cut`, `fuse`, `makeFillet` … und am Ende
  `Part.show(...)`. Skizzen und PartDesign sind für die KI oft instabil.
- **🧩 In FreeCAD öffnen** öffnet das Ergebnis in der normalen FreeCAD-Oberfläche zum Weiterarbeiten.
- **📁 Datei → STEP exportieren** liefert ein echtes Volumenmodell für andere CAD-Programme.

### Besonderheiten SolidCraft

[SolidCraft](https://solidcraft.io) ist ein freies, parametrisches CAD-Programm (MIT/Apache-2.0). Die KI
schreibt die Konstruktionsschritte als JSON-Befehlsliste, so wie sie auch die Oberfläche ausführt: Parameter,
Grundkörper, Skizze, Text, Extrusion, Boolesche Operationen.

```json
{"commands": [
  {"command": "parameters.add", "params": {"name": "breite", "expression": "40 mm", "comment": "[10:1:200] Breite in mm"}},
  {"command": "solid.box", "params": {"length": "breite", "width": 25, "height": 4, "corner": [0, 0, 0]}},
  {"command": "solid.cylinder", "params": {"diameter": 5, "height": 6, "base": ["breite - 6 mm", 12.5, -1], "operation": "cut"}}
]}
```

- Gerechnet wird mit `solidcraft-cli` ohne Oberfläche. Das Ergebnis kommt als STL und als STEP mit echten
  Flächen.
- NIT-CAD prüft das Skript vorher. JSON-Fehler meldet es mit Zeile, ohne SolidCraft zu starten. Kommentare
  (`//`) und überzählige Kommas, wie KI-Modelle sie gern schreiben, entfernt es selbst.
- Schlägt ein Schritt fehl, markiert NIT-CAD die Zeile dieses Befehls. Unbekannte Parameter erscheinen als
  Warnung.
- Parameter-Regler entstehen aus `parameters.add` mit einer Zahl. Den Bereich setzt der `comment`, z. B.
  `"[10:1:200] Breite in mm"`.
- **🧩 In SolidCraft öffnen** speichert die Konstruktion als SolidCraft-Design (`.sc`) und öffnet sie in der
  SolidCraft-Oberfläche. Dort geht es mit der Zeitleiste weiter.

### Besonderheiten PythonSCAD und OpenSCAD

- Parameter-Regler entstehen aus Kommentaren wie `dicke = 2.33; // [1.5:0.01:4] Dicke in mm` (wie im
  OpenSCAD-Customizer).
- OpenSCAD-Code rechnet NIT-CAD mit PythonSCAD, wenn es installiert ist. Das ist viel schneller.
- Beide liefern Dreiecksnetze, keine echten Flächen: kein STEP, keine FEM.

### Besonderheiten Onshape

- **▶ Berechnen** schreibt den FeatureScript-Code in das Feature Studio „KI-Feature“, fügt das Feature
  „KI-Bauteil“ in das Part Studio ein und zeigt das Ergebnis.
- Das alles passiert im Onshape-Dokument **„NIT-CAD“** des Schlüsselinhabers. Das Dokument wird beim ersten
  Mal angelegt.
- **Kosten:** etwa 5 API-Aufrufe je Berechnung, beim allerersten Mal etwa 9. Education-Konten haben 2.500
  Aufrufe pro Jahr. Den Zähler zeigt die Statusleiste.
- Deshalb wird im Reiter Onshape nur auf ausdrücklichen Klick auf **▶ Berechnen** gesendet: nicht beim
  Übernehmen aus dem Chat, nicht bei jeder Regler-Bewegung, und „Live“ ist aus. Ein Punkt am Knopf
  (▶ Berechnen ●) zeigt, dass noch nicht gesendet wurde.
- Die Versionsnummer in der ersten Codezeile (`FeatureScript 2600;`) setzt NIT-CAD automatisch auf die
  aktuelle Onshape-Version.
- Fehlende Klammern oder Python-Code erkennt NIT-CAD selbst, ohne API-Aufruf.
- **☁ Onshape → Aktuelles Modell nach Onshape senden** (aus den anderen Reitern):
  - FreeCAD und SolidCraft schicken STEP. Daraus wird in Onshape ein echtes Volumenmodell.
  - OpenSCAD und PythonSCAD schicken STL. Daraus wird ein Netzkörper.
  - Kosten: etwa 4–10 Aufrufe. Vor dem Senden fragt NIT-CAD nach.

## FEM für die Oberstufe

In den Reitern FreeCAD und SolidCraft gibt es unten den Reiter **FEM**:

1. Im 3D-Bild die eingespannten Flächen (blau) und die Kraftflächen (rot) anklicken.
2. Kraft in N und Richtung, Werkstoff (PLA, PETG, ABS, Stahl, Aluminium, Messing, Holz) und Netzfeinheit wählen.
3. **▶ FEM berechnen**: Gmsh vernetzt das Teil, CalculiX löst. Für ein Teil wie den Schlüsselanhänger dauert
   das 5–15 Sekunden.
4. Ergebnis: Vergleichsspannung nach von Mises (Farben, Legende, Ort des Maximums), Verschiebung (überhöht),
   **Sicherheit S = R / σ<sub>max</sub>** mit Bewertung, Hinweis auf Spannungsspitzen (Singularitäten).
5. **💬 Ergebnis an den Chat**: Die KI erklärt das Ergebnis oder schlägt Verbesserungen vor. **🧩 FEM in
   FreeCAD öffnen** öffnet die komplette Analyse im FEM-Arbeitsbereich von FreeCAD.

Geprüft am einseitig eingespannten Biegebalken (100 × 10 × 10 mm, Stahl, 100 N): FEM 59,6 N/mm² und
0,191 mm, von Hand 60,0 N/mm² und 0,1905 mm. Theorie, Grenzen und Aufgaben: **[docs/FEM.md](docs/FEM.md)**.

## Sicherheit

KI-Code ist ein Programm, und Programme können mehr als Körper bauen. NIT-CAD schützt deshalb so:

- **FreeCAD und PythonSCAD führen echtes Python aus.** Code, der aus dem Chat oder dem Browser kommt, rechnet
  NIT-CAD erst, wenn jemand ihn angesehen und in der **gelben Leiste** auf **▶ Ausführen** geklickt hat.
  Danach dürfen die Regler frei rechnen, bis wieder neuer Code von außen kommt.
- **Prüfung auf auffällige Befehle:** Imports wie `os`, `subprocess`, `socket`, Datei- und Löschbefehle,
  `eval`/`exec`, Netzwerkzugriffe, Base64-Tricks usw. machen die Leiste **rot** und nennen die Zeilen. Wer
  trotzdem ausführt, muss das noch einmal bestätigen.
- **SolidCraft:** Befehle für Dateien, Programm und Einstellungen (`file.…`, `doc.…`, `settings.…`,
  `plugin.…`) sind gesperrt. Speichern und Exportieren übernimmt NIT-CAD.
- **Onshape:** Die Schlüssel liegen geschützt auf dem Rechner. Die Anmeldung wird nur an `onshape.com`
  geschickt.
- **Lehrkräfte** können unter ⚙ Optionen → Sicherheit das automatische Ausführen (nur ohne Auffälligkeiten)
  und die SolidCraft-Dateibefehle freigeben.

Ehrlich gesagt: Die Prüfung ist eine Hilfe, keine Sandbox. Ein entschlossener Angreifer kann Python-Code so
verschleiern, dass keine Regel anschlägt. Die Freigabe durch einen Menschen ist deshalb der eigentliche Schutz.
OpenSCAD-Code und SolidCraft-Befehle können von sich aus keine Dateien löschen oder Programme starten.

## Für Lehrkräfte: AIS.chat-Dialogpartner

Unter **🎓 Lehrkräfte** gibt es sechs Vorlagen:

| Vorlage | Wofür |
|---|---|
| Konstruktionspartner – FreeCAD | Python-Skript im professionellen CAD, Rundungen, STEP, FEM. |
| Konstruktionspartner – SolidCraft | Parametrisches CAD mit Skizze, Extrusion und Zeitleiste; JSON-Befehle; STEP, FEM. |
| Konstruktionspartner – PythonSCAD | Informatik. Mit Variablen, Schleifen und Funktionen. |
| Konstruktionspartner – OpenSCAD | Einfacher Einstieg, ab Klasse 7. Die KI schreibt den Code, die Schüler passen ihn mit Reglern an. |
| Konstruktionspartner – Onshape | FeatureScript, Feature-Historie, Arbeit im Industrie-CAD. |
| Coach – OpenSCAD | Die Schüler programmieren selbst, die KI gibt nur Hinweise. |

**Warum ein Bot je Werkzeug und nicht einer für alles?** Es sind fünf verschiedene Sprachen. Ein Bot, der nur
eine davon kennt, vermischt sie nicht, braucht eine kürzere Anweisung und schreibt deutlich zuverlässigeren
Code. Die Klasse bekommt nur den Link zu dem Werkzeug, mit dem sie gerade arbeitet.

Jedes Feld der Vorlage hat einen eigenen **Kopieren**-Knopf:

1. Das Vorlagen-Fenster offen lassen.
2. Rechts in AIS.chat als Lehrkraft den Dialogpartner anlegen und die Felder einzeln einfügen.
3. Den Dialogpartner per Link oder QR-Code mit der Klasse teilen.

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
Einstellungen, die Chat-Anmeldung, die Onshape-Daten und den Ordner `Dokumente\CAD-Werkbank`.

## Wenn die 3D-Ansicht leer bleibt

In `config.json` den Eintrag `"software_webgl": true` setzen. Die Ansicht läuft dann ohne Grafiktreiber,
dafür langsamer.

## Für Entwickler

```
app/
  main.py              Hauptfenster, Leiste, Reiter, Sicherheitsfreigabe
  modes.py             die fünf Reiter (Reihenfolge, Spracherkennung)
  renderer.py          startet OpenSCAD/PythonSCAD/FreeCAD/SolidCraft ohne Oberfläche
  freecad_runner.py    läuft in freecadcmd: Skript ausführen, STL/STEP schreiben
  solidcraft.py        JSON prüfen, gesperrte Befehle, Fehler den Zeilen zuordnen
  onshape_client.py    Onshape-API (FeatureScript, STEP/STL-Import)
  fem.py, fem_panel.py FEM: Werkstoffe, Bedienung, Auswertung
  fem_runner.py        läuft in freecadcmd: Flächen, Gmsh-Netz, CalculiX, Ergebnis als JSON
  sicherheit.py        Prüfung von Python-Code auf auffällige Befehle
  chat_panel.py        KI-Chat (Knopf „In CAD übernehmen“), browser_panel.py, guide_panel.py
  viewer/              3D-Ansicht (three.js): Modell, Flächenwahl, FEM-Farben
  anleitung/           bebilderte Anleitung (HTML), beispiele/ die Beispieldateien
  lehrer_vorlagen.py   Dialogpartner-Vorlagen, prompts.py Start-Anweisungen
dev/
  anleitung_beispiele.py   setzt den Beispiel-Code in die Anleitungsseiten ein
  anleitung_bilder.py      erzeugt alle Bilder der Anleitung neu (startet NIT-CAD mit Test-Einstellungen)
onshape_test.py            Onshape-Test ohne Oberfläche (≈ 6–8 Aufrufe; --loeschen räumt auf)
```

## Danksagung und Lizenzen

- Das Beispiel „Einkaufswagenchip“ folgt dem Lernbaustein *CAD 1 – Einfache Körper erstellen* von Frank
  Trittler und Kolja Meyer ([cad1-os.nwt-online.de](https://cad1-os.nwt-online.de)).
- Idee „CAD mit KI“: [mintki.nitbw.de, Kapitel 8](https://mintki.nitbw.de/kapitel/08-cad-mit-ki.html).
- [three.js](https://threejs.org) (MIT-Lizenz) liegt in `app/viewer/vendor`, siehe
  [`LICENSE-three.js.txt`](app/viewer/vendor/LICENSE-three.js.txt).
- FreeCAD (LGPL), SolidCraft (MIT/Apache-2.0), PythonSCAD und OpenSCAD (GPL) sind eigenständige Programme.
  NIT-CAD enthält sie nicht, sondern startet die installierte oder heruntergeladene Version.
- Die Lizenz von NIT-CAD selbst ist noch nicht festgelegt.
