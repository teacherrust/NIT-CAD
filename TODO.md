# Aufgabenliste

Ideen und offene Aufgaben für NIT-CAD. Wer etwas übernehmen möchte: bitte zuerst ein
[Issue](https://github.com/teacherrust/NIT-CAD/issues) mit dem Titel der Aufgabe anlegen (oder ein vorhandenes
kommentieren). So arbeiten nicht zwei Leute an derselben Sache.

**Aufwand:** klein = ein Nachmittag · mittel = einige Tage · groß = Wochen

## So arbeiten wir

- Für jede Aufgabe einen eigenen Branch und einen Pull Request. Die Tests müssen grün sein (`python -m pytest`,
  läuft auch auf GitHub unter Windows, Linux und macOS).
- Neue Logik möglichst in eigene Module ohne Oberfläche (wie `abgabe.py`, `updater.py`) und dazu Tests in
  `tests/`. `python app/main.py --selbsttest` startet das ganze Fenster einmal durch.
- Jede sichtbare Änderung kommt in `CHANGELOG.md` unter *Unveröffentlicht*.
- Es gibt **zwei Anleitungen**, die von Hand gleich gehalten werden: in der App (`app/anleitung/*.html`) und
  auf GitHub (`docs/anleitung/*.md`). Bilder erzeugt `dev/anleitung_bilder.py` neu, Codebeispiele
  `dev/anleitung_beispiele.py`.
- Sprache in Oberfläche und Anleitung: Deutsch, kurz und für Schülerinnen und Schüler ab Klasse 7 verständlich.
- **Nie** API-Schlüssel, Onshape-Dokument-IDs oder persönliche Daten committen. Das Repository ist öffentlich.
- Onshape-Tests kosten API-Aufrufe (2.500 pro Jahr und Konto): nur mit eigenem Schlüssel und sparsam.

## Absichern

- [ ] **Probelauf mit einer Klasse.** Eine Doppelstunde mit echten Aufgaben. Festhalten, wo es hakt: Bedienung,
  Wartezeiten, Fehlermeldungen der KI. Ergebnisse als Issues anlegen. *(Aufwand: eine Doppelstunde)*
- [ ] **Aufgaben-Test für die Dialogpartner.** Für jedes Werkzeug 10 bis 15 typische Schüleraufgaben
  (Schlüsselanhänger, Handyhalter, Zahnrad, Namensschild …) mit den AIS.chat-Sprachmodellen durchspielen und
  zählen, wie oft der Code ohne Nachbessern läuft. Danach die Instruktionen in `app/dialogpartner/*.txt` und
  die Start-Anweisungen in `app/prompts.py` gezielt verbessern. Die Aufgaben als Sammlung ablegen, damit sich
  der Test bei neuen Sprachmodellen wiederholen lässt. *(mittel)*
- [ ] **Installer auf einem frischen Rechner prüfen:** *nur für mich*, *für alle Benutzer*, still mit
  `/VERYSILENT /ALLUSERS`, Vorgaben über `config.json` neben `NIT-CAD.exe`, Deinstallation. Dazu ein Update von
  einer Version auf die nächste, einmal mit *fragen* und einmal mit *automatisch*. *(klein)*
- [ ] **Installer signieren.** Ohne Code-Signatur warnt Windows SmartScreen beim ersten Start („Unbekannter
  Herausgeber“), und manche Schulnetze blockieren unsignierte Programme. Möglichkeiten: SignPath (kostenlos für
  Open Source) oder ein eigenes Zertifikat; Schritt in `.github/workflows/installer.yml` ergänzen. *(mittel)*
- [ ] **MSI-Paket** zusätzlich zur EXE, falls die Softwareverteilung einer Schule nur MSI annimmt (z. B. mit WiX
  aus `dist/NIT-CAD`). Vorher bei Schul-IT-Betreuern nachfragen, ob das gebraucht wird. *(mittel)*
- [ ] **Linux und macOS wirklich ausprobieren.** Die Starter `start.sh`/`start.command` und die portablen
  Downloads sind vorbereitet, aber kaum erprobt. Auf GitHub laufen die Tests ohne CAD-Programme, und
  `start.sh` wird dort ohne Internet eingerichtet und gestartet (ohne Bildschirm). Offen: Start per Klick aus
  dem App-Menü auf echten Desktops (GNOME/Wayland, KDE, Xfce), auch ohne `libxcb-cursor0`. *(mittel)*
- [x] **Onshape:** erledigt am 12.12.2026. `onshape_ergebnis.png` ist neu (`dev/anleitung_bilder.py --onshape`).
  Alle Bausteine aus `app/dialogpartner/onshape.txt` und `app/prompts.py` sind live geprüft, mit Maßen und
  Volumen: Grundkörper, Rundung, Fase, Lochreihe, Lochkreis, Skizzen (Rechteck, Kreis, Linie, Bogen, Sechseck,
  Polylinie, Seitenprofil), Drehkörper, opShell, opPattern, Spiegeln, Schrift erhaben und vertieft, beide
  Beispiele. Gefunden: `fSphere` mit Vektor scheitert (stand in `prompts.py` als erlaubt), und `box`, `map`,
  `array`, `string`, `number`, `boolean`, `case`, `default`, `type` sind als Namen verboten. Beides steht jetzt in
  den Anweisungen. Dabei behoben: Onshape übernimmt Code nur als Änderung gegenüber der zuletzt bekannten Fassung
  (`sourceMicroversion`); NIT-CAD prüft jetzt, ob der Code angekommen ist (Tests in `tests/test_onshape.py`).
- [ ] **Onshape: Übersetzungsfehler mit Zeilennummer zeigen.** Bisher meldet NIT-CAD nur „Onshape kann den Code
  nicht übersetzen“, weil die Antwort des Feature Studios keine Meldung enthält. Ausprobiert: Den Rumpf des
  Features als `function(context is Context, queries is map) { … }` an `POST /partstudios/…/featurescript`
  schicken (1 Aufruf). Die Antwort nennt unter `notices` Meldung und Zeile. *(klein bis mittel)*

## Für Schülerinnen und Schüler

- [x] **Messen in der 3D-Ansicht:** erledigt (Knopf 📏 Messen, `app/viewer/viewer.js`, Signal `measured`).
- [x] **Technische Zeichnung:** erledigt (`app/zeichnung.py`, `app/zeichnung_runner.py` für FreeCAD TechDraw,
  `app/zeichnung_dialog.py`). Offen:
  - [x] **Lagemaße der Bohrungen und Stufen:** erledigt (`massplan` in `app/zeichnung.py`): Maßketten von der
    linken bzw. unteren Kante, gleiche Abstände als Teilung, Sacklochtiefe, kurze Maße neben dem Pfeil.
  - [ ] **Fasen, Rundungen (R…) und Winkel** bemaßen; Maße auch rechts oder oben, wenn die Hilfslinie von links
    quer durchs Teil liefe (z. B. Laschenbreite am Anhänger). *(mittel)*
  - [ ] **Schnittansicht** (z. B. A–A durch die Bohrungen) für Teile mit vielen verdeckten Kanten. *(mittel)*
- [x] **Laserschneider-Export (DXF/SVG):** erledigt (`app/laser.py`): Schnitt an einer Stelle, Schatten (ganzer
  Umriss) und Gravur in Blau.
  - [x] **Mit echten Laserprogrammen prüfen:** Inkscape 1.4 geprüft (Größe, Farben, Ebenen, Reihenfolge).
    LightBurn, Trotec Ruby, xTool Creative Space und RDWorks nur nach deren Handbüchern; die Hinweise stehen in
    der Anleitung. Offen: einmal an einem echten Lasercutter der Schule ausprobieren und die Anleitung
    ergänzen. *(klein)*
- [x] **Modell mit einem Klick im Slicer öffnen:** erledigt (`app/slicer.py`, Knopf 🖨 in der 3D-Ansicht). Offen:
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

- [x] **Lernprotokoll als PDF:** erledigt (`lernprotokoll.pdf` im Abgabe-Paket, `abgabe.protokoll_pdf`).
- [ ] **Einstellungen sperren und Reiter ausblenden:** Vorgaben der Schule gibt es schon (`config.json` neben
  `NIT-CAD.exe`, siehe `app/config.py`). Es fehlt: Einträge, die Schülerinnen und Schüler nicht ändern können
  (z. B. Sicherheit, Updates), und eine Liste sichtbarer Reiter (z. B. ohne Onshape in Klasse 7).
  Ansatz: `"gesperrt": [...]` und `"reiter": [...]` in den Vorgaben, auswerten in `SettingsDialog` und
  `MainWindow._update_mode_tabs`. *(mittel)*
- [x] **Aufgabensammlung:** erledigt (`app/anleitung/aufgaben.html`, `docs/anleitung/aufgaben.md`, Lösungen
  `app/beispiele/aufgabe*`, Tests in `tests/test_aufgaben.py`). Offen: weitere Aufgaben für SolidCraft und
  Onshape, und Arbeitsblätter zum Ausdrucken. *(klein)*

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
- [x] **main.py aufteilen:** erledigt. Die Teile des Hauptfensters liegen in `app/fenster_*.py`,
  `app/einstellungen_dialog.py` und `app/selbsttest.py` (Übersicht im README unter „Für Entwickler“). Neue
  Methoden kommen in die passende Datei; `MainWindow` erbt sie über die Mixin-Klassen.
