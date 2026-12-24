# Aufgabenliste

Was bei NIT-CAD als Nächstes ansteht (Stand: Version 1.5.0, Dezember 2026). Wer etwas übernehmen möchte: bitte zuerst
ein [Issue](https://github.com/teacherrust/NIT-CAD/issues) mit dem Titel der Aufgabe anlegen (oder ein vorhandenes
kommentieren). So arbeiten nicht zwei Leute an derselben Sache.

**Aufwand:** klein = ein Nachmittag · mittel = einige Tage · groß = Wochen

## Als Nächstes

- [ ] **Aufgaben selbst kontrollieren.** Ein Knopf **✔ Prüfen** bei jeder Aufgabe vergleicht Größe und Volumen mit den
  Kontrollwerten und meldet zum Beispiel „2 mm zu breit“. Die Werte liefert das `loaded`-Signal der 3D-Ansicht (`size`,
  `volume`). Zu beachten: Das Teil darf gedreht liegen, und beim Namensschild ändert der eigene Name das Volumen.
  Bohrungen (Anzahl, Durchmesser, Lage) in einem zweiten Schritt. *(mittel)*
- [ ] **Tests mit echten CAD-Programmen.** Ein wöchentlicher Lauf auf GitHub installiert FreeCAD und PythonSCAD, rechnet
  alle Beispiele und Musterlösungen und vergleicht Maße und Volumen. Anlass: Die FEM scheiterte zweimal an FreeCAD 26.3
  (behoben in 1.3.1 und 1.5.0). So ein Lauf soll neue Programmversionen prüfen, bevor es die Klasse tut.
  *(klein bis mittel)*
- [ ] **Installer signieren,** damit Windows seltener warnt. Bedingungen geprüft am 24.12.2026: Die
  [SignPath Foundation](https://signpath.org/terms) signiert Open-Source-Projekte kostenlos. MIT-Lizenz und Bau auf GitHub
  passen; verlangt wird aber ein „nachweisbarer Ruf“ ohne feste Zahl. Als Herausgeber steht dann SignPath Foundation da, und
  jede Version muss jemand von Hand freigeben. Nötig sind außerdem: Zwei-Faktor-Anmeldung für alle im Team, ein Abschnitt
  „Code signing policy“ in der README und eine Datenschutzerklärung. **Die Warnung verschwindet nicht sofort:** Laut
  [Microsoft](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation) kann es Wochen und
  Hunderte Installationen dauern. Mit Signatur bleibt der erworbene Ruf aber über Updates hinweg erhalten.
  *(klein bis mittel, dazu Wartezeit)*

## Für Schülerinnen und Schüler

- [ ] **Nachbauen nach Zeichnung.** Eine neue Aufgabenart: NIT-CAD zeigt nur die technische Zeichnung, die Klasse baut das
  Teil nach, und **✔ Prüfen** vergleicht. So lernt man, Zeichnungen zu lesen. Die Zeichnung erzeugt `app/zeichnung.py`;
  braucht die Kontrolle von oben. *(klein bis mittel)*
- [ ] **In ein anderes Werkzeug übersetzen.** Ein Menüpunkt unter 💬 An Chat bittet die KI, den Code zum Beispiel von
  PythonSCAD nach FreeCAD zu übertragen. Ansatz: `translate_openscad` in `app/prompts.py`. *(klein)*
- [ ] **Onshape: Übersetzungsfehler mit Zeilennummer.** Bisher heißt es nur „Onshape kann den Code nicht übersetzen“.
  Ausprobiert: den Rumpf des Features als `function(context is Context, queries is map) { … }` an
  `POST /partstudios/…/featurescript` schicken (1 Aufruf), die Antwort nennt unter `notices` Meldung und Zeile.
  *(klein bis mittel)*

## Für Lehrkräfte

- [ ] **Eigene Aufgaben als Datei.** Die Lehrkraft gibt Text, Maße, Startcode und Kontrollwerte ein oder nimmt sie aus
  ihrem fertigen Modell. NIT-CAD speichert daraus eine Datei für Moodle, die Klasse öffnet sie in NIT-CAD. Braucht die
  Kontrolle von oben. *(mittel)*
- [ ] **Abgaben auf einen Blick.** Ein Fenster liest einen Ordner mit Abgabe-Paketen und zeigt eine Tabelle: Name, Bild,
  Maße, Anzahl der Fassungen, Anteil aus dem Chat, Abweichung von den Kontrollwerten. Dazu braucht das Paket eine
  Datei mit den Angaben in fester Form (bisher nur `info.txt`). Alles bleibt auf dem Rechner, und fremder Code wird nur
  angezeigt, nie von selbst ausgeführt. *(mittel)*
- [ ] **Aufgabensammlung erweitern.** Für SolidCraft und Onshape gibt es noch keine Aufgabe (bisher sechsmal PythonSCAD,
  dreimal FreeCAD). Außerdem: eine Steckverbindung für den Lasercutter und Arbeitsblätter zum Ausdrucken. *(klein je
  Aufgabe)*

## FEM und Oberstufe

- [ ] **FEM-Ergebnisse bei der Fassung speichern** (Lastfall, Werkstoff, größte Spannung, Sicherheit, Masse, Bild).
  Grundlage für die drei nächsten Punkte. `app/history.py` kennt bisher nur Größe und Volumen. *(klein bis mittel)*
- [ ] **FEM ins Abgabe-Paket:** eine Seite im Lernprotokoll mit Lastfall, Werkstoff, Ergebnisbild und Platz für die
  Rechnung von Hand. Bisher fehlt die FEM im Paket ganz. *(klein)*
- [ ] **Zwei Fassungen vergleichen:** Spannung, Verformung und Masse nebeneinander. *(mittel)*
- [ ] **Wettbewerb „Leicht, aber fest“:** Eine Brücke oder ein Haken soll eine Last halten und möglichst leicht sein.
  NIT-CAD führt die eigenen Fassungen in einer Rangliste nach Masse und Sicherheit. *(klein)*

## Ausprobieren und verteilen

- [ ] **Linux und macOS auf echten Rechnern.** Start per Klick aus dem App-Menü (GNOME/Wayland, KDE, Xfce), auch ohne
  `libxcb-cursor0`, portable CAD-Programme und Slicer (`.app`, Flatpak, AppImage). Auf GitHub laufen nur Tests ohne
  Bildschirm und ohne CAD-Programme. *(mittel)*
- [ ] **Lasercutter der Schule:** einen Export wirklich schneiden und die Anleitung ergänzen. Geprüft ist bisher nur
  Inkscape 1.4; LightBurn, Trotec Ruby, xTool Creative Space und RDWorks nur nach deren Handbüchern. *(klein)*
- [ ] **Schwingung, Wärme und mehrere Kräfte mit FreeCAD 1.0 und 1.1** nachrechnen (`tests/test_fem_rechnet.py`). Geprüft
  ist bisher nur 26.3. *(klein)*
- [ ] **MSI und opsi-Paket an einer Schule ausprobieren.** Auf GitHub wird das MSI installiert, gestartet und entfernt. Das
  opsi-Paket lief noch auf keinem opsi-Server. Gesucht ist eine Schule mit opsi, zum Beispiel über die paedML des
  Landesmedienzentrums. *(klein)*
- [ ] **Druck-Check: dünne Wände.** Wände unter etwa 0,8 mm druckt die übliche Düse nicht sauber. Bisher prüft NIT-CAD das
  nicht. *(mittel)*

## Aufräumen im Code

- [ ] **Eine Quelle für beide Anleitungen.** Die meisten Seiten gibt es viermal (App und GitHub, Deutsch und Englisch),
  und alle werden von Hand gleich gehalten. Ziel: Markdown schreiben, ein Skript in `dev/` erzeugt daraus die Seiten in
  der App samt Knöpfen. *(mittel)*
- [ ] **Große Dateien teilen:** `app/zeichnung.py` (1750 Zeilen) in Geometrie, Maße und Blatt, danach `app/main.py` und
  `app/fem_panel.py`. Am besten dann, wenn dort ohnehin etwas geändert wird. *(klein bis mittel)*

## Später

- [ ] **Mehrere Teile in Farbe:** Box und Deckel getrennt anzeigen, färben und einzeln exportieren. Bisher wird alles zu
  einem einfarbigen STL. *(mittel bis groß)*
- [ ] **Browser-Version für iPads und Chromebooks,** ohne Installation. Kommt ganz zum Schluss. Die 3D-Ansicht gibt es
  schon in three.js. *(sehr groß)*

**Bewusst nicht geplant:** OpenSCAD (seit 1.5.0 durch PythonSCAD ersetzt), build123d und CadQuery (an den Schulen in
Baden-Württemberg nicht im Einsatz).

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

<sub>Kurzfassung, Einzelheiten stehen im [CHANGELOG](CHANGELOG.md).</sub>

- [x] <sub>**Noch nicht veröffentlicht:** Druck-Check vor dem Slicer · Änderungen der KI im Code markiert · Problem melden ·
  größere Schrift im Code · FEM-Farben für Rot-Grün-Schwäche · MSI und opsi-Paket</sub>
- [x] <sub>**1.5.0:** mehrere Kräfte, Eigenfrequenzen und Wärme in der FEM · Radien, Fasen, Winkel und Schnitt A–A in der
  technischen Zeichnung · OpenSCAD entfernt</sub>
- [x] <sub>**1.4.0:** Oberfläche, Anleitung, Beispiele und Dialogpartner auf Englisch</sub>
- [x] <sub>**1.3.x:** Messen · technische Zeichnung · Aufgabensammlung · Lernprotokoll als PDF · Gravur und Schatten für den
  Lasercutter · `main.py` aufgeteilt · Linux-Start ohne Internet · Chat zurücksetzen</sub>
- [x] <sub>**1.2.x:** automatische Tests · Installer und Updates · Erklär mir das · Abgabe-Paket · Lasercutter-Export ·
  Slicer-Knopf</sub>
- [x] <sub>**Ausprobiert:** Doppelstunde mit einer Klasse · Aufgaben-Test für die Dialogpartner · Installer auf einem
  frischen Rechner · Onshape live (12.12.2026)</sub>
