# Aufgabenliste

Ideen und offene Aufgaben für NIT-CAD. Wer etwas übernehmen möchte: bitte zuerst ein
[Issue](https://github.com/teacherrust/NIT-CAD/issues) mit dem Titel der Aufgabe anlegen (oder ein vorhandenes
kommentieren). So arbeiten nicht zwei Leute an derselben Sache.

**Aufwand:** klein = ein Nachmittag · mittel = einige Tage · groß = Wochen

## Absichern

- [ ] **Linux und macOS wirklich ausprobieren.** Die Starter `start.sh`/`start.command` und die portablen
  Downloads sind vorbereitet, aber kaum erprobt. Auf GitHub laufen die Tests ohne CAD-Programme, und
  `start.sh` wird dort ohne Internet eingerichtet und gestartet (ohne Bildschirm). Offen: Start per Klick aus
  dem App-Menü auf echten Desktops (GNOME/Wayland, KDE, Xfce), auch ohne `libxcb-cursor0`. *(mittel)*
- [ ] **Onshape: Übersetzungsfehler mit Zeilennummer zeigen.** Bisher meldet NIT-CAD nur „Onshape kann den Code
  nicht übersetzen“, weil die Antwort des Feature Studios keine Meldung enthält. Ausprobiert: Den Rumpf des
  Features als `function(context is Context, queries is map) { … }` an `POST /partstudios/…/featurescript`
  schicken (1 Aufruf). Die Antwort nennt unter `notices` Meldung und Zeile. *(klein bis mittel)*
- [ ] **MSI-Paket** zusätzlich zur EXE, falls die Softwareverteilung einer Schule nur MSI annimmt (z. B. mit WiX
  aus `dist/NIT-CAD`). Vorher bei Schul-IT-Betreuern nachfragen, ob das gebraucht wird. *(mittel)*

## Für Schülerinnen und Schüler

- [ ] **Technische Zeichnung: Fasen, Rundungen (R…) und Winkel** bemaßen; Maße auch rechts oder oben, wenn die
  Hilfslinie von links quer durchs Teil liefe (z. B. Laschenbreite am Anhänger). In `app/zeichnung.py`.
  *(mittel)*
- [ ] **Technische Zeichnung: Schnittansicht** (z. B. A–A durch die Bohrungen) für Teile mit vielen verdeckten
  Kanten. *(mittel)*
- [ ] **Laser-Export an einem echten Lasercutter der Schule ausprobieren** und die Anleitung ergänzen. Bisher
  geprüft mit Inkscape 1.4; LightBurn, Trotec Ruby, xTool Creative Space und RDWorks nur nach deren
  Handbüchern. *(klein)*
- [ ] **Slicer unter macOS und Linux ausprobieren** (Namen der `.app`-Pakete, Flatpak-Kennungen, AppImages).
  Unter Windows geprüft mit Cura, Creality Print und FlashPrint. *(klein)*
- [ ] **Hilfe für den 3D-Druck:** Gewicht und Filamentverbrauch aus dem Volumen (Dichte je Material, Füllung),
  Warnung, wenn das Teil nicht aufs Druckbett passt (Druckbettgröße als Einstellung). *(klein bis mittel)*
- [ ] **In ein anderes Werkzeug übersetzen:** Ein Menüpunkt unter 💬 An Chat bittet die KI, den Code z. B. von
  OpenSCAD nach FreeCAD zu übertragen. Gut zum Vergleichen der CAD-Sprachen. Ansatz: neuer Textbaustein in
  `app/prompts.py` wie `explain_report`. *(klein)*
- [ ] **Soll-Ist-Vergleich:** Die Lehrkraft gibt Zielmaße oder ein Zielmodell (STL) vor, NIT-CAD vergleicht
  Größe und Volumen mit dem eigenen Modell und gibt eine Rückmeldung („2 mm zu breit“). Daten liefert schon das
  `loaded`-Signal der 3D-Ansicht (`size`, `volume`). *(mittel)*

## Für Lehrkräfte

- [ ] **Aufgabensammlung erweitern:** weitere Aufgaben für SolidCraft und Onshape, und Arbeitsblätter zum
  Ausdrucken. *(klein)*

## FEM und Oberstufe

- [ ] **Wettbewerb „Leicht, aber fest“:** Eine Brücke oder ein Haken soll eine Last halten und dabei möglichst
  leicht sein. NIT-CAD sammelt die Varianten mit Masse und Sicherheit in einer Rangliste. Masse und Sicherheit
  rechnet `app/fem_panel.py` schon aus. *(klein bis mittel)*
- [ ] **Zwei Varianten nebeneinander vergleichen:** Spannung, Verformung und Masse zweier Fassungen aus dem
  Verlauf. *(mittel)*
- [ ] **Mehr FEM:** mehrere Kräfte gleichzeitig, Eigenfrequenzen (Modalanalyse), Wärme. CalculiX kann das, die
  Vorbereitung steckt in `app/fem_runner.py`. *(mittel bis groß)*

## Größere Projekte

- [ ] **Sechster Reiter mit build123d oder CadQuery:** Python-CAD-Bibliotheken, die sich mit pip installieren
  lassen, also ohne eigenes CAD-Programm. Sie liefern echtes STEP, damit ginge auch FEM. Ansatz: neuer Eintrag in
  `app/modes.py`, Runner wie `app/freecad_runner.py`, Erkennung in `app/codeutil.py`, Start-Anweisung in
  `app/prompts.py`. *(mittel)*
- [ ] **Englische Oberfläche:** für bilinguale Klassen und Schulen außerhalb Deutschlands. Texte sammeln (Qt
  `tr()` oder eigene Tabelle), Anleitung übersetzen. *(groß)*
- [ ] **Browser-Version für iPads und Chromebooks**, ohne Installation. Zum Beispiel OpenSCAD als WebAssembly,
  die 3D-Ansicht gibt es schon in three.js. *(sehr groß)*

## So arbeiten wir

- Für jede Aufgabe einen eigenen Branch und einen Pull Request. Die Tests müssen grün sein (`python -m pytest`,
  läuft auch auf GitHub unter Windows, Linux und macOS).
- Neue Logik möglichst in eigene Module ohne Oberfläche (wie `abgabe.py`, `updater.py`) und dazu Tests in
  `tests/`. `python app/main.py --selbsttest` startet das ganze Fenster einmal durch.
- Jede sichtbare Änderung kommt in `CHANGELOG.md` unter *Unveröffentlicht*.
- Es gibt **zwei Anleitungen**, die von Hand gleich gehalten werden: in der App (`app/anleitung/*.html`) und
  auf GitHub (`docs/anleitung/*.md`). Bilder erzeugt `dev/anleitung_bilder.py` neu, Codebeispiele
  `dev/anleitung_beispiele.py`, beide auch für die englischen Seiten (`anleitung_bilder.py --englisch`).
- Sprache in Oberfläche und Anleitung: kurz und für Schülerinnen und Schüler ab Klasse 7 verständlich.
- **Deutsch und Englisch:** Jeder sichtbare Text steht als `t("deutsch", "englisch")` im Code (`app/sprache.py`).
  Lange Texte (Anleitung, Beispiele, Dialogpartner, docs) haben eine gleichnamige Datei im Unterordner `en/`; beide
  Fassungen werden zusammen geändert. `tests/test_sprache.py` meldet, was fehlt.
- **Nie** API-Schlüssel, Onshape-Dokument-IDs oder persönliche Daten committen. Das Repository ist öffentlich.
- Onshape-Tests kosten API-Aufrufe (2.500 pro Jahr und Konto): nur mit eigenem Schlüssel und sparsam.

## Erledigt

<sub>Zum Nachlesen, was schon umgesetzt ist. Einzelheiten stehen im [CHANGELOG](CHANGELOG.md).</sub>

- [x] <sub>**Probelauf mit einer Klasse:** eine Doppelstunde mit echten Aufgaben.</sub>
- [x] <sub>**Aufgaben-Test für die Dialogpartner:** typische Schüleraufgaben je Werkzeug mit den
  AIS.chat-Sprachmodellen durchgespielt, Instruktionen (`app/dialogpartner/*.txt`) und Start-Anweisungen
  (`app/prompts.py`) danach verbessert.</sub>
- [x] <sub>**Installer auf einem frischen Rechner geprüft:** *nur für mich*, *für alle Benutzer*, still mit
  `/VERYSILENT /ALLUSERS`, Vorgaben über `config.json` neben `NIT-CAD.exe`, Deinstallation, Update mit *fragen*
  und *automatisch*.</sub>
- [x] <sub>**Onshape live geprüft** (12.12.2026): alle Bausteine aus `app/dialogpartner/onshape.txt` und
  `app/prompts.py` mit Maßen und Volumen; `onshape_ergebnis.png` neu (`dev/anleitung_bilder.py --onshape`).
  Gefunden: `fSphere` mit Vektor scheitert, und `box`, `map`, `array`, `string`, `number`, `boolean`, `case`,
  `default`, `type` sind als Namen verboten. Onshape übernimmt Code nur als Änderung gegenüber der zuletzt
  bekannten Fassung (`sourceMicroversion`); NIT-CAD prüft jetzt, ob der Code angekommen ist
  (`tests/test_onshape.py`).</sub>
- [x] <sub>**Messen in der 3D-Ansicht** (Knopf 📏 Messen, `app/viewer/viewer.js`, Signal `measured`).</sub>
- [x] <sub>**Technische Zeichnung** (`app/zeichnung.py`, `app/zeichnung_runner.py` für FreeCAD TechDraw,
  `app/zeichnung_dialog.py`), mit Lagemaßen der Bohrungen und Stufen (`massplan`): Maßketten, Teilungen,
  Sacklochtiefe, kurze Maße neben dem Pfeil.</sub>
- [x] <sub>**Laserschneider-Export (DXF/SVG)** (`app/laser.py`): Schnitt an einer Stelle, Schatten und Gravur;
  mit Inkscape 1.4 geprüft.</sub>
- [x] <sub>**Modell mit einem Klick im Slicer öffnen** (`app/slicer.py`, Knopf 🖨 in der 3D-Ansicht).</sub>
- [x] <sub>**Lernprotokoll als PDF** (`lernprotokoll.pdf` im Abgabe-Paket, `abgabe.protokoll_pdf`).</sub>
- [x] <sub>**Aufgabensammlung** (`app/anleitung/aufgaben.html`, `docs/anleitung/aufgaben.md`, Lösungen
  `app/beispiele/aufgabe*`, Tests in `tests/test_aufgaben.py`).</sub>
- [x] <sub>**main.py aufgeteilt:** Die Teile des Hauptfensters liegen in `app/fenster_*.py`,
  `app/einstellungen_dialog.py` und `app/selbsttest.py` (Übersicht im README unter „Für Entwickler“). Neue
  Methoden kommen in die passende Datei; `MainWindow` erbt sie über die Mixin-Klassen.</sub>
