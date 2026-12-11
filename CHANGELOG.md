# Änderungen

Alle wichtigen Änderungen an NIT-CAD stehen in dieser Datei.
Das Format folgt [Keep a Changelog](https://keepachangelog.com/de/1.1.0/), die Versionsnummern folgen
[Semantic Versioning](https://semver.org/lang/de/).

## [Unveröffentlicht]

### Geändert

- **Neues Logo:** ein Mix aus dem NIT-Logo (Buchstaben, helles W, Eckklammern) und dem bisherigen CAD-Logo
  (3D-Extrusion, Maßlinie, KI-Funke). Symbole, Banner und Bilder der Anleitung sind neu erzeugt.
- `dev/logo.py` erzeugt aus `app/icons/nitcad.svg` alle Symbolgrößen, eine Windows-ICO-Datei mit mehreren
  Größen und das Banner.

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

[Unveröffentlicht]: https://github.com/teacherrust/NIT-CAD/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/teacherrust/NIT-CAD/releases/tag/v1.0.0
