![NIT-CAD – Konstruieren mit KI, sofort in 3D](docs/banner.png?v=1.5.0)

[![Version 1.5.0](https://img.shields.io/badge/Version-1.5.0-2b6cb0)](CHANGELOG.md) [![Lizenz: MIT](https://img.shields.io/badge/Lizenz-MIT-green)](LICENSE) [![Plattform: Windows | Linux | macOS](https://img.shields.io/badge/Plattform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)](docs/anleitung/einrichtung.md) [![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)

**Deutsch** · [English](README.en.md)

# NIT-CAD

**Konstruieren mit KI – sofort in 3D.** NIT-CAD ist eine Desktop-App für den Unterricht in NIT-NwT, Technik und
Informatik, ab Klasse 8. Es ist eine Schnittstelle zwischen AIS.chat (oder anderen KI-Assistenten) und verschiedenen CAD-Tools. Links stehen echte CAD-Programme mit 3D-Ansicht, rechts der KI-Chat (z. B. AIS.chat).
Die Schülerinnen und Schüler beschreiben ihr Bauteil, die KI schreibt den Code, und NIT-CAD rechnet ihn sofort zu
einem 3D-Körper. Maße ändert man mit Schiebereglern. Das Ergebnis lässt sich als STL drucken, als STEP
weitergeben oder in der Oberstufe mit der **Finite-Elemente-Methode (FEM)** auf Festigkeit, Schwingung und Wärme prüfen.

![Das Fenster von NIT-CAD: links FreeCAD mit dem Einkaufswagenchip, rechts der KI-Chat](docs/bild_fenster.png?v=1.5.0)

## Inhalt

- [Funktionen](#funktionen)
- [Schnellstart](#schnellstart)
- [Anleitung](#anleitung)
- [FEM für die Oberstufe](#fem-für-die-oberstufe)
- [Sicherheit](#sicherheit)
- [Für Lehrkräfte](#für-lehrkräfte)
- [Für Entwicklerinnen und Entwickler](#für-entwicklerinnen-und-entwickler)
- [Lizenz und Danksagung](#lizenz-und-danksagung)

## Funktionen

| Reiter | Sprache | Rechnet auf | Ergebnis | FEM |
|---|---|---|---|---|
| **FreeCAD** | FreeCAD-Python-Skript (Arbeitsbereich Part) | diesem PC | STL, **STEP**, FreeCAD-Datei | ✔ |
| **SolidCraft** | JSON-Befehlsliste (Parameter, Skizze, Extrusion …) | diesem PC | STL, **STEP**, 3MF, SolidCraft-Design | ✔ |
| **PythonSCAD** | Python mit einfachen Grundkörpern | diesem PC | STL, 3MF | – |
| **Onshape** | FeatureScript | Onshape-Server (API-Schlüssel) | Feature im Onshape-Dokument, STL | – |

- **Leiste ganz links:** 💬 KI-Chat, 🌐 Browser mit Adresszeile, 📖 bebilderte Anleitung.
- **Code aus dem Chat** kommt mit einem Klick (▶ In CAD übernehmen) in den passenden Reiter. NIT-CAD erkennt die
  Sprache am Code.
- **Parameter-Regler** entstehen aus Kommentaren im Code. Jede Fassung landet mit Vorschaubild im **Verlauf**.
- **Fehlermeldungen** gehen per Klick an den Chat. Die KI verbessert dann ihren Code.
- **Was hat die KI geändert?** Neue und geänderte Zeilen sind im Code blau markiert, auf Wunsch mit Vorher und Nachher.
- **💬 Erklär mir das:** Rechtsklick auf eine Codezeile, und die KI erklärt genau diese Zeile. Verstehen statt nur
  kopieren.
- **Klare Leisten:** Oben 📁 Datei und die vier Reiter, darunter nur die Knöpfe des gewählten Reiters. Direkt über
  dem Code: ↶ Zurück, ↷ Vor, 📋 Einfügen, 📄 Kopieren und 💬 Erklär mir das.
- **🖨 Direkt in den Slicer:** Ein Klick öffnet das Modell im Slicer des 3D-Druckers. NIT-CAD findet PrusaSlicer,
  UltiMaker Cura, Bambu Studio, OrcaSlicer, Creality Print, FlashPrint und viele weitere von selbst.
- **🔎 Druck-Check:** Vorher prüft NIT-CAD, ob das Teil aufs Druckbett passt, flach aufliegt und ohne Stützen auskommt, und
  schätzt Gewicht und Filament.
- **📏 Messen:** Zwei Punkte im Modell anklicken, Abstand ablesen. Ecken rasten ein.
- **✂ Lasercutter:** Schnitt an einer Stelle oder der ganze Umriss (Schatten) als SVG oder DXF, Schrift und
  Vertiefungen auf Wunsch als blaue Gravur (Maße in mm, Gravur und Löcher zuerst). Für flache Teile aus Sperrholz,
  Pappe oder Acryl.
- **📐 Technische Zeichnung:** Vorderansicht, Draufsicht und Seitenansicht mit Maßen (Gesamtmaße, Lage der
  Bohrungen, Stufen, Durchmesser und Tiefen, Radien, Fasen und Winkel), Mittellinien und Schriftfeld als PDF
  (Projektionsmethode 1 nach DIN ISO 5456-2). Auf Wunsch mit Schnitt A–A und Schraffur. Mit FreeCAD sind die Kanten
  exakt.
- **📦 Abgabe-Paket:** Code, Modell, Bild und Verlauf mit Namen in einer ZIP-Datei, zum Beispiel für Moodle.
  Dazu ein Lernprotokoll als PDF, das zeigt, wie die Konstruktion entstanden ist.
- **Aufgabensammlung:** neun Aufgaben in drei Stufen mit Kontrollmaßen, Hilfen und Musterlösungen, die ein Klick
  in den richtigen Reiter lädt.
- **FEM für die Oberstufe:** Einspannung und Kraft anklicken, Werkstoff wählen, rechnen. Das Ergebnis zeigt
  Spannungen, Verformung und Sicherheit. Dazu Eigenfrequenzen (Schwingung) und Wärme.
- **Sicherheit:** Python-Code aus dem Chat läuft erst nach Freigabe. Verdächtige Befehle werden markiert.
- **Vorlagen für Lehrkräfte:** fertige AIS.chat-Dialogpartner, einer je Werkzeug.
- **Portable CAD-Programme:** Fehlende Programme lädt NIT-CAD auf Wunsch herunter, ohne Installation.
- **Deutsch und Englisch:** Oberfläche, Anleitung, Beispiele, Aufgaben, Start-Anweisungen und Dialogpartner gibt es in
  beiden Sprachen. NIT-CAD folgt der Sprache des Betriebssystems oder der Wahl unter ⚙ Optionen.
- **Hell oder dunkel:** NIT-CAD folgt dem Farbschema des Betriebssystems oder bleibt fest hell bzw. dunkel.
- **Für alle gut zu sehen:** größere Schrift für den Beamer (Strg + Mausrad) und FEM-Farben für Rot-Grün-Schwäche.
- **Installer und Updates:** Für Windows gibt es einen Installer, für die Schul-IT auch als MSI und opsi-Paket.
  NIT-CAD meldet neue Versionen und spielt sie auf Wunsch selbst ein.

## Schnellstart

**Windows, am einfachsten:** unter [Releases](https://github.com/teacherrust/NIT-CAD/releases) den Installer
`NIT-CAD-Setup-<version>.exe` laden und doppelklicken. Python ist enthalten, Administratorrechte braucht es nicht.
Weiter bei Schritt 3. Für die Schul-IT: [stille Installation und Vorgaben](docs/anleitung/einrichtung.md#installer-für-die-schul-it).

**Alle Systeme, aus dem Quelltext:**

1. **Herunterladen:** unter [Releases](https://github.com/teacherrust/NIT-CAD/releases) die neueste Version →
   *Source code (zip)*, und entpacken. Oder mit Git:
   ```
   git clone https://github.com/teacherrust/NIT-CAD.git
   ```
2. **Starten:**

   | System | Starter |
   |---|---|
   | Windows | `start.bat` doppelklicken |
   | Linux | `bash start.sh` (einmal `bash start.sh menue` trägt NIT-CAD ins App-Menü ein) |
   | macOS | `start.command` doppelklicken (vorher einmal `chmod +x start.command start.sh`) |

   Beim ersten Start richtet das Skript die Python-Umgebung ein. Das dauert ein paar Minuten.
3. **CAD-Programm:** Fehlt eines, bietet NIT-CAD an, eine portable Version zu laden.
4. **Loslegen:** 📖 **Anleitung** öffnen und das Beispiel laden.

**Voraussetzungen:**

- Python 3.13 (Windows, nicht beim Installer) bzw. 3.10 oder neuer (Linux, macOS)
- mindestens eines davon: [FreeCAD](https://www.freecad.org) 1.0 oder neuer (für FEM nötig),
  [SolidCraft](https://solidcraft.io), [PythonSCAD](https://pythonscad.org)
  oder ein [Onshape](https://www.onshape.com)-Konto mit API-Schlüssel

Entwickelt und getestet unter Windows 11. Die Starter für Linux und macOS sind vorbereitet, aber noch wenig
erprobt. Rückmeldungen sind willkommen.

Alles Weitere (portable Programme, Onshape-Schlüssel, Ordner, Tasten, Probleme):
**[Installation und Einrichtung](docs/anleitung/einrichtung.md)**.

## Anleitung

Die bebilderte Anleitung begleitet ein durchgehendes Beispiel: einen **Einkaufswagenchip als
Schlüsselanhänger**, in jedem der vier Programme. In NIT-CAD steht sie unter 📖 **Anleitung**. Dort lädt ein
Knopf jedes Beispiel direkt. Auf GitHub:

| Seite | Inhalt |
|---|---|
| [Übersicht](docs/anleitung/README.md) | Das Fenster, der Ablauf in sechs Schritten, welcher Reiter wofür |
| [Installation und Einrichtung](docs/anleitung/einrichtung.md) | Starten, CAD-Programme, Optionen, Onshape-Schlüssel, Tasten, Ordner, Hilfe bei Problemen |
| [FreeCAD](docs/anleitung/freecad.md) | Python-Skript im professionellen CAD, STEP, FEM |
| [SolidCraft](docs/anleitung/solidcraft.md) | Parametrisches CAD mit JSON-Befehlen |
| [PythonSCAD](docs/anleitung/pythonscad.md) | Der einfache Einstieg: Python mit Grundkörpern, Schleifen und Funktionen |
| [Onshape](docs/anleitung/onshape.md) | FeatureScript im Industrie-CAD |
| [FEM](docs/anleitung/fem.md) | Festigkeit, Schwingung und Wärme berechnen (Oberstufe): Theorie, Bedienung, Aufgaben |
| [Aufgaben](docs/anleitung/aufgaben.md) | Neun Bauteile in drei Stufen, mit Kontrollmaßen, Hilfen und Musterlösungen |
| [Sicherheit](docs/anleitung/sicherheit.md) | Warum KI-Code eine Freigabe braucht |
| [Für Lehrkräfte](docs/anleitung/lehrkraefte.md) | Unterrichtsideen, Dialogpartner, Schulrechner, Datenschutz |

![Die Anleitung in NIT-CAD](docs/bild_anleitung.png?v=1.5.0)

## FEM für die Oberstufe

In den Reitern FreeCAD und SolidCraft gibt es den Reiter **FEM**:

1. Im 3D-Bild die eingespannten Flächen (blau) und die Kraftflächen (rot) anklicken.
2. Kraft und Richtung, Werkstoff und Netzfeinheit wählen.
3. **▶ FEM berechnen**: Gmsh vernetzt das Teil, CalculiX löst die Gleichungen, lokal mit FreeCAD.
4. Das Ergebnis zeigt die Vergleichsspannung nach von Mises in Farben, die Verformung und die
   **Sicherheit S = R / σ<sub>max</sub>**.

Auch **mehrere Kräfte gleichzeitig**, **Eigenfrequenzen** (Beispiel: eine Stimmgabel mit 440 Hz) und die **Temperatur**
im Bauteil (Beispiel: ein Kühlkörper) lassen sich berechnen.

Geprüft am einseitig eingespannten Biegebalken (100 × 10 × 10 mm, Stahl, 100 N): Die FEM liefert 59,6 N/mm² und
0,191 mm, die Rechnung von Hand 60,0 N/mm² und 0,1905 mm.
→ **[FEM-Anleitung mit Theorie und Aufgaben](docs/anleitung/fem.md)**

![FEM am Einkaufswagenchip](docs/bild_fem.png?v=1.5.0)

## Sicherheit

KI-Code ist ein Programm, und Programme können mehr als Körper bauen.

- **FreeCAD und PythonSCAD** führen echtes Python aus. Code aus dem Chat oder dem Browser läuft erst, wenn jemand
  ihn angesehen und auf **▶ Ausführen** geklickt hat.
- Auffällige Befehle (Dateien löschen, Programme starten, Internetzugriffe …) machen die Leiste **rot**.
- **SolidCraft:** Befehle für Dateien und Programm sind gesperrt.
- **Onshape:** Die Schlüssel liegen geschützt auf dem Rechner. Gesendet wird nur auf Klick.

Die Prüfung ist eine Hilfe, keine Sandbox. Der eigentliche Schutz ist die Freigabe durch einen Menschen.
→ **[Sicherheit im Detail](docs/anleitung/sicherheit.md)**

## Für Lehrkräfte

Unter **🎓 Lehrkräfte** liegen vier Vorlagen für AIS.chat-Dialogpartner: je einer für FreeCAD, SolidCraft,
PythonSCAD und Onshape. Jedes Feld lässt sich einzeln kopieren; die fertigen Dialogpartner öffnen sich
direkt in AIS.chat.
→ **[Unterrichtsideen, Dialogpartner, Schulrechner](docs/anleitung/lehrkraefte.md)**

📄 **[Kurzvorstellung als PDF](docs/NIT-CAD_Kurzvorstellung.pdf):** NIT-CAD auf einer Seite, mit QR-Code zum
Download. Zum Ausdrucken oder Weiterschicken an Kolleginnen und Kollegen.

## Für Entwicklerinnen und Entwickler

NIT-CAD ist in Python mit [PySide6](https://doc.qt.io/qtforpython-6/) (Qt 6, QtWebEngine) geschrieben. Die
3D-Ansicht nutzt [three.js](https://threejs.org). Die CAD-Programme laufen ohne Oberfläche als eigene Prozesse.

```
app/
  main.py              Hauptfenster: Aufbau, Reiter, Berechnen, Sicherheitsfreigabe, Verlauf, Sitzung, Start
  fenster_leisten.py   Leisten oben (📁 Datei, Reiter, Knöpfe des Reiters) und die Leiste über dem Code
  fenster_chat.py      alles an den KI-Chat (Fehler, Code, Bild, Erklär mir das, Vorlagen)
  fenster_code.py      Schriftgröße, „Das ist neu im Code“, Unterschied zwischen zwei Fassungen
  fenster_weitergeben.py  FreeCAD, SolidCraft, Onshape, Slicer (🖨), Lasercutter, technische Zeichnung
  fenster_datei.py     Neu, Öffnen, Speichern, Exportieren, Abgabe-Paket
  fenster_updates.py   Updates nachsehen, fragen, laden, einspielen
  fenster_basis.py     Gemeinsames (Name, Beispiele, ModeState); einstellungen_dialog.py ⚙ Optionen
  selbsttest.py        python app/main.py --selbsttest
  config.py            Einstellungen (mit Vorgaben der Schule) und Suche nach den CAD-Programmen
  updater.py           neue Version finden, laden, einspielen (Installer, ZIP-Ordner, git)
  abgabe.py            Abgabe-Paket (ZIP mit Übersichtsseite und Lernprotokoll-PDF); abgabe_dialog.py das Fenster
  slicer.py            Slicer finden (Registry, Programmordner, /Applications, Flatpak, AppImage) und starten
  druckcheck.py        Druck-Check (Druckbett, Auflage, Einzelteile, Überhänge, Gewicht); druck_dialog.py das Fenster
  aenderungen.py       zwei Fassungen vergleichen; unterschied_dialog.py das Fenster „Vorher / Nachher“
  problem.py           Bericht für „Problem melden“, ohne Namen, Ordner und Schlüssel; problem_dialog.py das Fenster
  laser.py             Lasercutter: Schnitt, Schatten, Gravur als SVG/DXF; laser_dialog.py das Fenster dazu
  zeichnung.py         technische Zeichnung: Ansichten, verdeckte Kanten, Kreise, Maße, Blatt, PDF;
                       zeichnung_merkmale.py (Rundungen, Fasen, Winkel), zeichnung_schilder.py (Platz für die
                       Beschriftung), zeichnung_schnitt.py (Schnitt A–A), zeichnung_runner.py (läuft in freecadcmd:
                       TechDraw), zeichnung_dialog.py das Fenster
  version.py           Versionsnummer, Autor, Lizenz
  sprache.py           Deutsch oder Englisch: t("deutsch", "englisch") an jeder Textstelle, datei() für ganze Seiten
  modes.py             die vier Reiter, codeutil.py Spracherkennung
  renderer.py          startet PythonSCAD/FreeCAD/SolidCraft ohne Oberfläche
  freecad_runner.py    läuft in freecadcmd: Skript ausführen, STL/STEP schreiben
  solidcraft.py        JSON prüfen, gesperrte Befehle, Fehler den Zeilen zuordnen
  onshape_client.py    Onshape-API (FeatureScript, STEP/STL-Import)
  fem.py, fem_panel.py FEM: Werkstoffe, Bedienung, Auswertung
  fem_runner.py        läuft in freecadcmd: Flächen, Gmsh-Netz, CalculiX, Ergebnis als JSON
  sicherheit.py        Prüfung von Python-Code auf auffällige Befehle
  theme.py             Hell- und Dunkelmodus: Farbtabellen, Palette, Umschalten zur Laufzeit
  chat_panel.py        KI-Chat („In CAD übernehmen“); browser_panel.py, guide_panel.py
  portable.py          portable CAD-Programme laden und prüfen
  viewer/              3D-Ansicht (three.js): Modell, Flächenwahl, Messen, FEM-Farben
  anleitung/           Anleitung in der App (HTML, Bilder); beispiele/ die Beispiele und Musterlösungen
  lehrer_vorlagen.py   Dialogpartner-Vorlagen; prompts.py Start-Anweisungen (englisch: prompts_en.py)
  dialogpartner/       Instruktionen der AIS.chat-Dialogpartner (Textdateien)
                       Unterordner en/ in anleitung/, beispiele/ und dialogpartner/: die englische Fassung
docs/anleitung/        Anleitung für GitHub (Markdown); en/ auf Englisch
dev/
  anleitung_beispiele.py   setzt den Beispiel-Code in beide Anleitungen ein
  anleitung_bilder.py      erzeugt alle Bilder der Anleitung neu (--englisch: die englischen)
  logo.py                  erzeugt aus app/icons/nitcad.svg die Symbole, nitcad.ico und das Banner
  flyer.py                 erzeugt die Kurzvorstellung docs/NIT-CAD_Kurzvorstellung.pdf aus flyer/flyer.html
onshape_test.py            Onshape-Test ohne Oberfläche (≈ 6–8 Aufrufe; --loeschen räumt auf)
tests/                     automatische Tests (pytest), ohne CAD-Programme und ohne Internet
installer/                 Installer für Windows: nitcad.spec (PyInstaller), nitcad.iss (Inno Setup), build.py
.github/workflows/         tests.yml (Windows, Linux, macOS), installer.yml (baut den Installer je Version)
```

**Tests:**

```
python -m pip install -r requirements-dev.txt
python -m pytest
```

Die Tests laufen bei jedem Push auf GitHub unter Windows, Linux und macOS. `python app/main.py --selbsttest`
startet das ganze Fenster, probiert die Funktionen durch und beendet sich mit 0 (in Ordnung) oder 1. Ist ein
CAD-Programm installiert, rechnet der Selbsttest auch ein Beispiel durch.

**Texte in zwei Sprachen:** Jeder sichtbare Text steht als `t("deutsch", "englisch")` direkt im Code. Ein Test
(`tests/test_sprache.py`) meldet deutsche Texte ohne englische Fassung und Seiten, die auf Englisch fehlen.

**Installer** (Windows, mit [Inno Setup 6](https://jrsoftware.org/isdl.php)):

```
python -m pip install -r requirements-build.txt
python installer/build.py
```

Das ergibt `dist/NIT-CAD-Setup-<version>.exe`. Sobald auf GitHub eine Version veröffentlicht wird, baut
`installer.yml` den Installer und hängt ihn an. Dort findet ihn auch die Update-Suche. Die Version steht in
`app/version.py` und muss zum Tag passen (`v1.2.0` ↔ `1.2.0`).

**Mitmachen:** Offene Aufgaben stehen in der [Aufgabenliste (TODO.md)](TODO.md). Fehler und Ideen bitte als
[Issue](https://github.com/teacherrust/NIT-CAD/issues) melden. Änderungen am Code bitte als Pull Request: Die Tests
laufen dann automatisch auf Windows, Linux und macOS, und der Maintainer prüft und übernimmt sie. Alle Änderungen
stehen im [CHANGELOG](CHANGELOG.md).

## Lizenz und Danksagung

NIT-CAD steht unter der **[MIT-Lizenz](LICENSE)**. © 2026 Volker Rust.

- Das Beispiel „Einkaufswagenchip“ folgt dem Lernbaustein *CAD 1 – Einfache Körper erstellen* von Frank
  Trittler und Kolja Meyer ([cad1-os.nwt-online.de](https://cad1-os.nwt-online.de)).
- Die Idee „CAD mit KI“ stammt von Tobias Schaffner und aus [mintki.nitbw.de, Kapitel 8](https://mintki.nitbw.de/kapitel/08-cad-mit-ki.html).
- [three.js](https://threejs.org) (MIT-Lizenz) liegt in `app/viewer/vendor`, siehe
  [LICENSE-three.js.txt](app/viewer/vendor/LICENSE-three.js.txt).
- FreeCAD (LGPL), SolidCraft (MIT/Apache-2.0), PythonSCAD (GPL) sind eigenständige Programme.
  NIT-CAD enthält sie nicht. Es startet die installierte oder heruntergeladene Version.
- Onshape ist ein Produkt von PTC. NIT-CAD nutzt die öffentliche Onshape-API mit dem Schlüssel des Nutzers.

**Maintainer:** Volker Rust ([@teacherrust](https://github.com/teacherrust)) – betreut das Projekt, übernimmt
Beiträge und veröffentlicht neue Versionen.

**Mitwirkende:** Tobias Schaffner ([@schaffnerteacher](https://github.com/schaffnerteacher))
