# Änderungen

Alle wichtigen Änderungen an NIT-CAD stehen in dieser Datei.
Das Format folgt [Keep a Changelog](https://keepachangelog.com/de/1.1.0/), die Versionsnummern folgen
[Semantic Versioning](https://semver.org/lang/de/).

## [Unveröffentlicht]

### Hinzugefügt

- Linux: `bash start.sh menue` trägt NIT-CAD ins App-Menü ein, danach startet es per Klick. Muss noch etwas
  eingerichtet werden, öffnet sich dabei ein Terminalfenster mit Fortschritt und Fehlermeldung.
- Linux und macOS: Start ohne Internet. Liegen die Python-Pakete im Ordner `pakete` neben `start.sh` (oder in
  `NITCAD_PAKETE`), installiert `start.sh` sie von dort, auch in Teilen gelieferte große Pakete. Hilft in
  Schulnetzen, die den pip-Server sperren.

### Geändert

- Linux: Fehlt `libxcb-cursor0`, bricht `start.sh` mit dem Befehl zum Nachinstallieren ab, statt das Fenster
  stumm scheitern zu lassen. Klarere Meldungen, wenn Python, `python3-venv` oder Pakete fehlen.

## [1.2.1] – 2026-12-11

### Hinzugefügt

- **🖨 Direkt in den Slicer:** Ist ein Modell berechnet, steht unten rechts in der 3D-Ansicht der Knopf
  **🖨 An …** (z. B. *An Cura*). Ein Klick speichert das Modell als STL in `Dokumente\NIT-CAD\3D-Druck` und öffnet es
  im Slicer. NIT-CAD findet PrusaSlicer, UltiMaker Cura, Bambu Studio, OrcaSlicer, Creality Print, FlashPrint,
  Orca-Flashforge, Creality Slicer, Anycubic Slicer, ElegooSlicer, QIDI Studio, Snapmaker Orca und Luban,
  SuperSlicer, ideaMaker, Simplify3D, MatterControl, CHITUBOX und Lychee (Windows: Liste der installierten
  Programme und Programmordner; macOS: /Applications; Linux: Befehle, Flatpak, AppImages). Über den Pfeil am Knopf
  wählt man einen anderen Slicer, das Standardprogramm für STL oder ein eigenes Programm. Die Schul-IT kann den
  Slicer in der `config.json` vorgeben (`"slicer": "flashprint"`). Geprüft mit Cura 5.14, Creality Print 7.3 und
  FlashPrint 5.8.
- **✂ Für den Lasercutter (SVG, DXF)** (📁 Datei und Pfeil am Knopf 🖨): Das Modell wird an einer wählbaren Stelle
  durchgeschnitten, von oben, von vorn oder von der Seite. Eine Vorschau zeigt den Umriss mit Maßen, Löchern und
  Schnittlänge und warnt bei Lücken im Modell. Gespeichert wird als SVG (mm, rote Haarlinien) und/oder DXF (R12,
  Ebene SCHNEIDEN). Die Löcher stehen vor der Außenkontur, damit der Laser zuerst innen schneidet.
- **fobizz als KI-Chat:** Unter ⚙ Optionen stehen neben der KI-Chat-Adresse die Knöpfe **AIS.chat** und
  **fobizz**. Ein Klick trägt die Adresse ein; *fobizz* ist der Schüler-Login `https://app.fobizz.com/go`, auf dem
  die Lernenden den Code aus dem KI-Klassenraum der Lehrkraft eingeben.

## [1.2.0] – 2026-12-11

### Hinzugefügt

- **Installer für Windows** (`NIT-CAD-Setup-<version>.exe`): Python und alle Pakete sind enthalten. Installation
  *nur für mich* ohne Administratorrechte oder *für alle Benutzer*. Die Schul-IT kann still verteilen
  (`/VERYSILENT /ALLUSERS`) und mit einer `config.json` neben `NIT-CAD.exe` Vorgaben für alle Benutzer machen,
  z. B. die Chat-Adresse oder `"updates": "aus"`.
- **Updates:** NIT-CAD schaut höchstens einmal am Tag auf GitHub nach einer neuen Version. Unter ⚙ Optionen →
  Updates gibt es *melden und fragen* (Voreinstellung), *automatisch laden und beim Schließen einspielen* und
  *aus*. Mit dem Installer läuft der neue Installer still durch. Im ZIP-Ordner werden die Programmdateien
  ersetzt, nachdem der alte Stand gesichert wurde. Bei einem git-Klon gibt es nur einen Hinweis.
- **💬 Erklär mir das:** Rechtsklick auf eine Codezeile (oder mehrere markierte) schickt sie mit der Bitte um eine
  einfache Erklärung an den KI-Chat, ohne dass die KI neuen Code schreibt. Auch über 💬 An Chat.
- **📦 Abgabe-Paket** (📁 Datei): Code, STL, STEP, ein Bild der 3D-Ansicht und auf Wunsch alle Fassungen aus dem
  Verlauf mit Name, Klasse und Aufgabe in einer ZIP-Datei, z. B. für Moodle. Die Seite `uebersicht.html` darin
  zeigt alles auf einen Blick und weist darauf hin, wenn Modell und Code nicht zusammenpassen.
- **Automatische Tests** (`tests/`, pytest) und **GitHub Actions**: Bei jedem Push laufen die Tests unter
  Windows, Linux und macOS. Für jede veröffentlichte Version baut GitHub den Installer.
- **Selbsttest:** `python app/main.py --selbsttest` startet das Fenster mit eigenen Test-Einstellungen, probiert
  die Funktionen durch und rechnet ein Beispiel, wenn ein CAD-Programm da ist.
- **Aufgabenliste** `TODO.md` für alle, die an NIT-CAD mitarbeiten.

### Geändert

- `start.bat` richtet die Python-Pakete auch nach einer Änderung von `requirements.txt` neu ein (wie `start.sh`).
  Beim ersten Start nach diesem Update geschieht das einmal.
- Gespeichert werden in `config.json` nur noch Einstellungen, die von der Voreinstellung abweichen.

## [1.1.3] – 2026-12-11

Erste veröffentlichte Version mit den Änderungen aus 1.1.2: neues Logo mit Schriftzug CAD, Dunkelmodus,
Coach-Vorlage entfernt.

### Behoben

- Auf GitHub zeigten README und Anleitung teils noch die alten Bilder mit dem Stern im Logo, weil der Browser sie
  zwischengespeichert hatte. Die Bildadressen tragen jetzt die Version (`?v=1.1.3`), so lädt jeder Browser die
  aktuellen Bilder.
- Das Versions-Abzeichen im README zeigte noch 1.0.0.

## [1.1.2] – 2026-12-11

### Hinzugefügt

- **Dunkelmodus:** Unter ⚙ Optionen → Darstellung gibt es *Automatisch* (wie das Betriebssystem), *Hell* und
  *Dunkel*; die Umstellung wirkt sofort. Im Dunkelmodus sind Leisten, Code-Editor mit eigenen Code-Farben,
  3D-Ansicht, FEM, Anleitung und Fenster für Lehrkräfte dunkel. KI-Chat und andere Webseiten dunkelt der
  eingebaute Browser selbst ab (abschaltbar). Bisher sah NIT-CAD auf Rechnern mit dunklem Windows halb hell,
  halb dunkel aus; die Voreinstellung *Automatisch* behebt das.

### Geändert

- **Logo:** Statt des Funkens steht jetzt groß der Schriftzug **CAD** unter den Buchstaben; die Maßlinie ist nach
  oben rechts gewandert. Der Schriftzug liegt als Umriss im SVG und sieht deshalb auch ohne die Schrift Segoe UI
  überall gleich aus. Symbole, Banner und Bilder der Anleitung sind neu erzeugt.

### Entfernt

- Die Vorlage **Coach – selbst programmieren lernen (OpenSCAD)**. Unter 🎓 Lehrkräfte bleiben die fünf
  Konstruktionspartner für FreeCAD, SolidCraft, PythonSCAD, OpenSCAD und Onshape.

## [1.1.0] – 2026-12-11

### Hinzugefügt

- **Fertige Dialogpartner in AIS.chat:** Unter 🎓 Lehrkräfte öffnet „Fertig in AIS.chat öffnen: …“ einen schon
  eingerichteten Dialogpartner im Standard-Browser. Das Vorlagen-Fenster zeigt den Link mit „In AIS.chat öffnen“
  und „Link kopieren“, dazu den Hinweis, dass man im Browser bei AIS.chat als Lehrkraft angemeldet sein muss.
  Fertig eingerichtet sind **Free** (FreeCAD), **Kim** (SolidCraft), **Ronja** (PythonSCAD), **Ranya** (OpenSCAD)
  und **Helene** (Onshape).
- Die Instruktionen der Dialogpartner liegen als Textdateien in `app/dialogpartner/`.

### Geändert

- **Obere Leiste aufgeräumt**, wie in anderen Programmen üblich: 📁 Datei ganz links, daneben ▶ Berechnen (als
  hervorgehobener Knopf) und 📋 Einfügen, dann 💬 An Chat, ☁️ Onshape und 🧩 im CAD-Programm öffnen. Die Reiter
  stehen jetzt unter der Leiste, die Schalter Auto-Übernahme und Live rechts daneben. Die Bilder der Anleitung
  sind neu erzeugt.
- **Alle sechs Dialogpartner-Vorlagen** folgen dem neuen AIS.chat-Formular: Name des Dialogpartners,
  Kurzbeschreibung, Sprachmodell, Instruktionen und Einstiegsfrage. Die Instruktionen sind wie das
  AIS.chat-Beispiel gegliedert (Simulierte Person, Zielgruppe, Kontext, Verhalten). Dazu kommen eine
  Befehlsreferenz, Regeln für den 3D-Druck, die echten Fehlermeldungen mit Lösungen und ein vollständiges
  Beispiel. Befehle und Beispiele sind mit FreeCAD 1.1, SolidCraft 0.61, PythonSCAD 1.2 und OpenSCAD 2021.01
  geprüft; bei Onshape die Grundbausteine live, der Rest nach der Onshape-Dokumentation.
- Neue Namen: **Free** (FreeCAD), **Ronja** (PythonSCAD), **Ranya** (OpenSCAD), **Helene** (Onshape). Kim bleibt
  bei SolidCraft und beim Coach.
- Das Vorlagen-Fenster zeigt bei Kurzbeschreibung (500) und Instruktionen (50.000) die Zeichengrenze an.
- **Neues Logo:** ein Mix aus dem NIT-Logo (Buchstaben, helles W, Eckklammern) und dem bisherigen CAD-Logo
  (3D-Extrusion, Maßlinie, KI-Funke). Symbole, Banner und Bilder der Anleitung sind neu erzeugt.
- `dev/logo.py` erzeugt aus `app/icons/nitcad.svg` alle Symbolgrößen, eine Windows-ICO-Datei mit mehreren
  Größen und das Banner.

### Sicherheit

- **⚙ Optionen → Sicherheit** erklärt jetzt, warum die beiden Kästchen besser leer bleiben. Die Anleitung
  „Sicherheit“ enthält dieselbe Empfehlung.
- Die Sicherheitsprüfung meldet jetzt auch PythonSCAD-Befehle, die Code oder Dateien von außen laden:
  `nimport` (Python-Code aus dem Internet), `osimport`, `osinclude`, `osuse` und `scad`.

## [1.0.0] – 2026-12-11

Erste veröffentlichte Version.

### Hinzugefügt

- **Fünf CAD-Reiter** mit Code-Editor, 3D-Ansicht, Parameter-Reglern und Verlauf: FreeCAD, SolidCraft,
  PythonSCAD, OpenSCAD und Onshape.
- **Leiste links** mit KI-Chat (AIS.chat), Browser mit Adresszeile und bebilderter Anleitung.
- **Code aus dem Chat übernehmen** per Knopf „▶ In CAD übernehmen“ oder Auto-Übernahme. Die Sprache wird
  erkannt und der passende Reiter gewählt.
- **Bebilderte Anleitung** je Reiter mit dem Beispiel „Einkaufswagenchip“, in der App (HTML) und auf GitHub
  (Markdown).
- **FEM für die Oberstufe** in den Reitern FreeCAD und SolidCraft:
  - Einspannung und Kraft per Klick setzen, sieben Werkstoffe zur Auswahl.
  - Gerechnet wird mit Gmsh und CalculiX aus FreeCAD.
  - Ergebnis: Vergleichsspannung, Verformung und Sicherheit.
- **Sicherheit:**
  - Python-Code aus Chat und Browser läuft erst nach Freigabe.
  - Auffällige Befehle werden gemeldet.
  - SolidCraft-Dateibefehle sind gesperrt.
  - Lehrkräfte können beides lockern.
- **Onshape:**
  - FeatureScript rechnen, STEP/STL hochladen, Aufrufzähler.
  - Gesendet wird nur nach ausdrücklichem Klick.
- **Lehrkräfte-Vorlagen** für AIS.chat-Dialogpartner, eine je Werkzeug.
- **Portable CAD-Programme:** Fehlende Programme lassen sich von den offiziellen Projektseiten laden; die
  Prüfsumme wird kontrolliert.
- **Starter** für Windows, Linux und macOS.
- **Umzug:** Einstellungen und Daten der Vorgängerversion „CAD-Werkbank“ werden übernommen.

[Unveröffentlicht]: https://github.com/teacherrust/NIT-CAD/compare/v1.2.1...HEAD
[1.2.1]: https://github.com/teacherrust/NIT-CAD/compare/v1.2.0...v1.2.1
[1.2.0]: https://github.com/teacherrust/NIT-CAD/compare/v1.1.3...v1.2.0
[1.1.3]: https://github.com/teacherrust/NIT-CAD/compare/v1.1.2...v1.1.3
[1.1.2]: https://github.com/teacherrust/NIT-CAD/compare/v1.1.0...v1.1.2
[1.1.0]: https://github.com/teacherrust/NIT-CAD/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/teacherrust/NIT-CAD/releases/tag/v1.0.0
