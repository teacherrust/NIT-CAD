# Änderungen

Alle wichtigen Änderungen an NIT-CAD stehen in dieser Datei.
Das Format folgt [Keep a Changelog](https://keepachangelog.com/de/1.1.0/), die Versionsnummern folgen
[Semantic Versioning](https://semver.org/lang/de/).

## [Unveröffentlicht]

## [1.6.0] – 2026-12-26

### Neu

- **Druck-Check vor dem Slicer.** Ein Klick auf 🖨 prüft zuerst das Modell: Passt es aufs Druckbett? Liegt es flach auf?
  Schwebt ein Teil in der Luft? Braucht es Stützen? Dazu Gewicht und Filament. Ist alles in Ordnung, öffnet sich der Slicer
  wie bisher. Sonst zeigt ein Fenster Hinweise, und die Überhänge sind im 3D-Bild orange. Beim ersten Mal wählt man den
  Drucker aus. Auch unter 📁 Datei → 🔎 Druck-Check.
- **Zeigen, was die KI geändert hat.** Kommt neuer Code aus dem Chat, sind die geänderten Zeilen blau markiert, gelöschte
  Stellen mit einem roten Dreieck am Rand. „Vorher / Nachher“ stellt beide Fassungen untereinander. Im Verlauf zeigt ein
  Rechtsklick den Unterschied zur Fassung davor oder zum Code im Editor.
- **Problem melden** (❓ Hilfe): NIT-CAD stellt Version, System und Fehlermeldung zusammen, zum Kopieren oder als ausgefülltes
  Issue auf GitHub. Namen, Ordner und Schlüssel werden vorher entfernt. Verschickt wird nichts von selbst.
- **Größere Schrift im Code** für den Beamer: Strg + Mausrad, Strg+Plus und Strg+Minus oder unter ⚙ Optionen. Strg+0 stellt
  die normale Größe her.
- **FEM-Farben für Rot-Grün-Schwäche:** Unter ⚙ Optionen → FEM-Farben gibt es die Skala „Viridis“ (violett bis gelb).
- **MSI und opsi-Paket für die Schul-IT.** An jeder Version hängen jetzt neben der Setup-Datei ein MSI und ein Paket für
  opsi. So verteiltes NIT-CAD sucht nicht selbst nach Updates. Für die Setup-Datei gibt es dafür den Schalter `/VERTEILT=1`.
- Neue Vorgaben für die `config.json` der Schule: `druckbett`, `druck_material`, `druck_fuellung`, `druckcheck`,
  `code_schrift`, `fem_farben`.

### Behoben

- Auf Englisch steht in der Titelzeile jetzt „untitled“ statt „unbenannt“, solange der Code nicht gespeichert ist.

## [1.5.0] – 2026-12-23

### Neu

- **FEM: Eigenfrequenzen.** Bei *Berechnung* „Eigenfrequenzen (Schwingung)“ wählen: NIT-CAD berechnet die ersten sechs
  Eigenfrequenzen mit und ohne Einspannung und zeigt jede Eigenform bewegt im 3D-Bild. Neues Beispiel **Stimmgabel** für
  den Kammerton a′ (440 Hz).
- **FEM: Wärme.** Flächen mit fester Temperatur oder Heizleistung anklicken, Umgebung und Kühlung wählen (ruhende Luft,
  Lüfter, fließendes Wasser): NIT-CAD zeigt die Temperatur an jeder Stelle und warnt, wenn ein Kunststoff weich wird.
  Mit einer Einspannung kommen auch Wärmespannung und Sicherheit heraus. Neues Beispiel **Kühlkörper**.
- **FEM: mehrere Kräfte gleichzeitig.** ＋ fügt eine weitere Kraft hinzu (bis zu sechs), mit eigenen Flächen, eigener
  Größe und Richtung. Zwei Kräfte auf derselben Fläche ergeben eine schräge Kraft.
- FEM-Anleitung (Deutsch und Englisch): Abschnitte zu mehreren Kräften, Schwingung, Wärme und Wärmespannung mit
  Vergleichsrechnungen von Hand, vier neue Aufgaben, Werkstofftabelle mit Wärmewerten.
- **Technische Zeichnung: Schnitt A–A.** Die Vorder- oder die Seitenansicht lässt sich als Schnitt zeichnen, mit
  Schraffur, Schnittverlauf, Pfeilen und Buchstaben. NIT-CAD schlägt eine Stelle durch die Bohrungen vor; sie lässt sich
  verschieben.
- **Technische Zeichnung: Radien, Fasen und Winkel** werden bemaßt („4× R8“, „1×45°“, „30°“). Gleiche Größen stehen nur
  einmal da, für den Rest steht ein Hinweis über dem Schriftfeld.

### Entfernt

- **Der Reiter OpenSCAD ist weg.** NIT-CAD arbeitet jetzt mit vier Programmen: FreeCAD, SolidCraft, PythonSCAD und
  Onshape. PythonSCAD baut dieselben Körper mit Python. Auch der portable Download von OpenSCAD, die Anleitungsseite und
  die Vorlage für den Dialogpartner „Ranya“ sind entfallen.
- Wer eine OpenSCAD-Datei (`.scad`) öffnet oder OpenSCAD-Code aus dem Chat übernimmt, bekommt angeboten, ihn von der KI
  nach PythonSCAD übersetzen zu lassen. Stand in NIT-CAD 1.4 noch Code im Reiter OpenSCAD, liegt er nach dem ersten
  Start als `openscad.scad` im Arbeitsordner.

### Geändert

- **Aufgaben 1, 2, 4 und 5** (Namensschild, Untersetzer, Handyständer, Bohrerständer) sind jetzt PythonSCAD-Aufgaben,
  mit neuen Hilfen und Musterlösungen. Maße und Kontrollwerte sind gleich geblieben.
- Technische Zeichnung: Maße stehen auch rechts oder über einer Ansicht, wenn die Hilfslinie sonst quer durch das Teil
  liefe (z. B. die Breite einer Lasche). Durchmesser aus dem Dreiecksnetz sind genau (30 statt 29,98).
- FEM: Wer eine Einstellung ändert (Kraft, Werkstoff, Netz …), sieht nicht mehr das alte Ergebnis, sondern wieder die
  Flächen mit den Pfeilen, bis neu gerechnet ist.

### Behoben

- **FEM mit FreeCAD 26.3 unter Windows:** Gmsh startete auf vielen Rechnern nicht, weil FreeCAD 26.3 die Datei
  `libomp140.x86_64.dll` nicht mitliefert. NIT-CAD gleicht das jetzt selbst aus, ohne die FreeCAD-Installation zu ändern.
- FEM: Beim groben Netz scheiterten Teile mit Bohrungen (z. B. der Regalwinkel aus Aufgabe 7) an verzerrten Elementen,
  gemeldet wurde aber „nicht ausreichend eingespannt“. NIT-CAD vernetzt jetzt von selbst noch einmal mit geraden
  Elementkanten; hilft auch das nicht, nennt die Meldung den wirklichen Grund.

## [1.4.0] – 2026-12-23

### Neu

- **NIT-CAD auf Englisch:** Oberfläche, 3D-Ansicht, Meldungen, bebilderte Anleitung, alle Beispiele, die
  Aufgabensammlung mit Musterlösungen, die Start-Anweisungen für die KI, die fünf Dialogpartner-Vorlagen, das
  Abgabe-Paket mit Lernprotokoll und die technische Zeichnung gibt es jetzt in beiden Sprachen. In den englischen
  Beispielen heißen auch die Parameter englisch (`diameter`, `thickness` …); die Körper sind dieselben.
- **⚙ Optionen → Sprache / Language:** *Automatisch* folgt dem Betriebssystem (Deutsch, sonst Englisch), oder die
  Sprache fest wählen. NIT-CAD startet nach dem Umstellen neu. Für die Schul-IT: `"language"` in `config.json`
  (`auto`, `de`, `en`) oder die Umgebungsvariable `NITCAD_LANG`.
- **Dokumentation auf Englisch:** [README.en.md](README.en.md) und [docs/anleitung/en](docs/anleitung/en/README.md),
  auf jeder Seite ein Link zur anderen Sprache. Auch die Meldungen von `start.bat` und `start.sh` sind zweisprachig.

### Geändert

- Auf einem Rechner, dessen Betriebssystem nicht auf Deutsch eingestellt ist, startet NIT-CAD jetzt auf Englisch.
  Zurück auf Deutsch: ⚙ Options → Sprache / Language → *Deutsch*.
- Zahlenfelder zeigen das Dezimalzeichen passend zur Sprache von NIT-CAD (2,5 oder 2.5).
- Einstellungsfenster: Auf kleinen Bildschirmen lässt sich der Inhalt scrollen, statt dass Texte abgeschnitten werden.

### Behoben

- Sicherheitsprüfung: Harmlose englische Namen wie `socket(…)` oder `connect(…)` in einer Konstruktion färben die
  Leiste nicht mehr rot. Wirkliche Netzwerkbefehle (`import socket`, `socket.…(`, `.connect(`) werden weiter markiert.
- Anleitung und Fenstertexte: einige veraltete Angaben berichtigt (Lasercutter „Umriss“, Lage der Bohrungen in der
  technischen Zeichnung, Hilfe 2 in Aufgabe 6).

## [1.3.2] – 2026-12-14

### Behoben

- KI-Chat: AIS.chat stürzt an Codeblöcken ohne Sprachangabe ab („Es ist leider ein Fehler aufgetreten“,
  „Expected `string` for `aliasOrLanguage`, got `undefined`“). Weil der Chat gespeichert ist, kam der Fehler nach
  jedem Neuladen wieder. Das passierte z. B., wenn Code oder eine aus Onshape kopierte Meldung von Hand eingefügt
  wurde: Eingerückte Zeilen werden dort zu einem Codeblock ohne Sprache. Jetzt setzt NIT-CAD eingefügten Code
  und eingerückte Meldungen selbst in einen Codeblock mit Sprachangabe, bei leerem Eingabefeld mit dem Satz
  „Hier kommt mein aktueller Code:“ bzw. „Hier kommt der aktuelle Code oder die Fehlermeldung:“. Codeblöcke ohne
  Sprache bekommen beim Einfügen `text`. „Fehler an Chat senden“ schreibt jede Meldung in eine Zeile.
- AIS.chat: „▶ In CAD übernehmen“ erschien an jedem Codeblock doppelt, weil AIS.chat Codeblöcke verschachtelt.
- Neuer Knopf **🧹** über dem Chat: „Chat zurücksetzen und neu anmelden“ löscht die Anmeldung (Cookies)
  und den Speicher der Chat-Seite. Wer sich mit einem Klassen-Code anmeldet, ist danach ein neuer
  Schüler mit einem neuen, leeren Chat. Andere Seiten im eingebauten Browser bleiben angemeldet. Zeigt der
  Chat nur noch die Fehlermeldung, erscheint darüber ein Hinweis mit diesem Knopf.
- Windows: Wurde die Ersteinrichtung abgebrochen, fehlte in der Python-Umgebung pip, und `start.bat` meldete bei
  jedem Start nur „No module named pip“. Jetzt installiert `start.bat` pip nach und legt eine kaputte Umgebung
  (z. B. nach dem Deinstallieren von Python) neu an. Scheitert die Einrichtung, bleibt das Fenster mit einer
  verständlichen Meldung offen, statt sich still zu schließen; das gilt auch, wenn kein Python gefunden wird.

### Geändert

- Dialogpartner-Vorlagen (alle fünf) und Start-Anweisungen: Die KI schreibt jeden Codeblock mit Sprachangabe,
  auch kurze Ausschnitte, und kennt die neuen Einleitungssätze. **Lehrkräfte:** Bei schon eingerichteten
  Dialogpartnern in AIS.chat das Feld **Instruktionen** neu kopieren (🎓 Lehrkräfte → Dialogpartner: …).

- README: Volker Rust ([@teacherrust](https://github.com/teacherrust)) steht als Maintainer, Tobias Schaffner
  ([@schaffnerteacher](https://github.com/schaffnerteacher)) als Mitwirkender. Neue Datei `.github/CODEOWNERS`:
  GitHub bittet bei jedem Pull Request automatisch den Maintainer um Prüfung. „Mitmachen“ beschreibt den Weg
  über Pull Requests.

## [1.3.1] – 2026-12-13

### Hinzugefügt

- Linux: `bash start.sh menue` trägt NIT-CAD ins App-Menü ein, danach startet es per Klick. Muss noch etwas
  eingerichtet werden, öffnet sich dabei ein Terminalfenster mit Fortschritt und Fehlermeldung.
- Linux und macOS: Start ohne Internet. Liegen die Python-Pakete im Ordner `pakete` neben `start.sh` (oder in
  `NITCAD_PAKETE`), installiert `start.sh` sie von dort, auch in Teilen gelieferte große Pakete. Hilft in
  Schulnetzen, die den pip-Server sperren. Die automatischen Tests auf GitHub richten NIT-CAD so unter Linux und
  macOS ein und starten den Selbsttest.

### Geändert

- Linux: Fehlt `libxcb-cursor0`, bricht `start.sh` unter X11 mit dem Befehl zum Nachinstallieren ab, statt das
  Fenster stumm scheitern zu lassen. Unter Wayland startet NIT-CAD ohne die Bibliothek direkt auf Wayland und
  zeigt nur einen Hinweis. Klarere Meldungen, wenn Python, `python3-venv` oder Pakete fehlen.
- Linux, Start per Klick: Beendet sich NIT-CAD gleich nach dem Start wieder, bleibt das Terminalfenster mit den
  letzten Meldungen offen (alle in `.venv-linux/letzter-start.log`).
- Tobias Schaffner steht jetzt in der Autorenliste im README, beide Autoren mit ihrem GitHub-Namen
  ([@teacherrust](https://github.com/teacherrust), [@schaffnerteacher](https://github.com/schaffnerteacher)).
  Das Copyright bleibt bei Volker Rust.

### Behoben

- FEM mit FreeCAD 26.3: Die Rechnung brach ab, weil FreeCAD zwei Einstellungen umbenannt bzw. umgestellt hat
  (Gmsh-Eingabedatei, geometrische Nichtlinearität). Läuft jetzt mit 1.1 und 26.3.

## [1.3.0] – 2026-12-12

### Hinzugefügt

- **📏 Messen in der 3D-Ansicht:** Knopf oben in der Ansicht, dann zwei Punkte anklicken. NIT-CAD zeigt den
  Abstand und seine Anteile in X, Y und Z. Ecken in der Nähe des Mauszeigers rasten ein, damit man genau von Kante
  zu Kante misst. Ein neuer Klick beginnt eine neue Messung.
- **📐 Technische Zeichnung (PDF)** (📁 Datei): drei Ansichten auf einem A4-Blatt, wie im Technikunterricht
  (Projektionsmethode 1 nach DIN ISO 5456-2): Vorderansicht, darunter die Draufsicht, rechts daneben die
  Seitenansicht von links. Bemaßt werden die Gesamtmaße, die Lage der Bohrungen von der linken bzw. unteren Kante
  aus (gleiche Abstände als Teilung, z. B. „7× 15 (=105)“), Stufen im Umriss (Wanddicke, Fußhöhe), die Durchmesser
  (gleiche zusammengefasst, z. B. „6× Ø10“) und bei Sacklöchern die Tiefe („Ø10, 40 tief“ oder einmal „alle
  Bohrungen 15 tief“). Passt eine Maßzahl nicht zwischen die Maßhilfslinien, steht sie neben dem Pfeil. Dazu
  Mittellinien, verdeckte Kanten gestrichelt (abschaltbar) und ein Schriftfeld mit Benennung, Name,
  Klasse, Datum und Maßstab. Der Maßstab wird automatisch aus den Normmaßstäben 10:1 bis 1:100 gewählt oder von
  Hand. Hat der Reiter ein STEP-Modell (FreeCAD, SolidCraft) und ist FreeCAD installiert, rechnet FreeCAD die Kanten
  genau (TechDraw, ohne Fenster). Sonst projiziert NIT-CAD das Dreiecksnetz und erkennt Kreise selbst.
- **Lasercutter: Schatten und Gravur.** Neben dem *Schnitt an einer Stelle* gibt es den **Schatten**: den ganzen
  Umriss von oben, auch bei Schrägen und Fasen. Mit **Gravur** kommt ein zweiter Schnitt knapp unter der Oberseite
  als blaue Linien in die Datei, für Schrift und Vertiefungen. NIT-CAD schlägt die Höhe dafür selbst vor.
- **Lernprotokoll als PDF im Abgabe-Paket** (`lernprotokoll.pdf`, voreingestellt): Name, Klasse, Aufgabe,
  Arbeitszeit, die eigenen Gedanken, ein Bild des Modells, alle Fassungen aus dem Verlauf mit Vorschaubild und den
  geänderten Codezeilen (+/−) und am Ende der fertige Code. Auf Wunsch kommt auch die technische Zeichnung als
  `zeichnung.pdf` dazu.
- **Aufgabensammlung** (📖 Anleitung → Aufgaben, auf GitHub `docs/anleitung/aufgaben.md`): neun Aufgaben in drei
  Stufen, vom Namensschild bis zum Regalwinkel mit FEM. Jede mit Lernziel, Maßen, Kontrollwerten, Hilfen zum
  Aufklappen, einer Idee für den Chat und einer Musterlösung, die ein Knopf in den richtigen Reiter lädt
  (`app/beispiele/aufgabe1_…` bis `aufgabe9_…`).
- **Kurzvorstellung als PDF** (`docs/NIT-CAD_Kurzvorstellung.pdf`): NIT-CAD auf einer Seite mit allen Funktionen
  und einem QR-Code zur GitHub-Seite, zum Weitergeben an Kolleginnen und Kollegen. `dev/flyer.py` erzeugt sie neu.

### Geändert

- **Neue Leisten oben:** Ganz oben links steht **📁 Datei**, abgesetzt daneben die fünf Reiter (FreeCAD, SolidCraft,
  PythonSCAD, OpenSCAD, Onshape). Der gewählte Reiter geht nahtlos in die zweite Zeile über. Dort stehen nur die
  Knöpfe, die zu diesem Reiter gehören: ▶ Berechnen, Live, 💬 An Chat, ☁️ Onshape und 🧩 In FreeCAD/SolidCraft
  öffnen.
- **Leiste über dem Code:** ↶ Zurück und ↷ Vor (je Reiter, auch nach „In CAD übernehmen“), 📋 Einfügen und
  Auto-Übernahme, 📄 Kopieren und 💬 Erklär mir das. Einfügen steht damit dort, wo der Code landet, und nicht mehr
  oben.
- **Für Entwickler:** `app/main.py` ist aufgeteilt (vorher rund 2.300 Zeilen, jetzt rund 1.100). Eigene Dateien
  haben jetzt die Leisten (`fenster_leisten.py`), die Chat-Anbindung (`fenster_chat.py`), das Weitergeben an
  FreeCAD, SolidCraft, Onshape, Slicer und Lasercutter (`fenster_weitergeben.py`), Datei und Export
  (`fenster_datei.py`), die Updates (`fenster_updates.py`), das Fenster ⚙ Optionen (`einstellungen_dialog.py`) und
  der Selbsttest (`selbsttest.py`). An der Bedienung ändert sich dadurch nichts.
- **Lasercutter-Dateien für mehr Programme:** In der SVG trägt jede Linie ihre Farbe selbst, und Gravur und Schnitt
  sind eigene Ebenen (in Inkscape sichtbar). In SVG und DXF steht die Gravur vor dem Schnitt, die Löcher vor der
  Außenkontur. Geprüft mit Inkscape 1.4 (Größe auf 0,1 mm genau, Farben, Reihenfolge). Die Anleitung erklärt, was
  in LightBurn, xTool Creative Space, Trotec Ruby und RDWorks einzustellen ist.
- **Knöpfe über der Anleitung** brechen in eine zweite Zeile um, wenn die rechte Seite schmal ist. Die rechte Seite
  lässt sich dadurch schmaler ziehen als bisher.

### Behoben

- **Onshape-Anweisungen live geprüft:** Alle FeatureScript-Bausteine aus der Start-Anweisung und aus der Vorlage
  für den Dialogpartner Helene wurden in Onshape gerechnet und nachgemessen. Die Start-Anweisung empfahl `fSphere`,
  das mit einem Mittelpunkt als Vektor scheitert; jetzt steht dort `opSphere`. Neu in beiden Anweisungen: Wörter
  wie `box`, `map` oder `type` sind in FeatureScript reserviert und dürfen keine Namen sein.
- **Onshape zeigte unter Umständen ein altes Bauteil:** Wurde der Code im Onshape-Dokument inzwischen anders
  geändert (zum Beispiel im Browser), übernahm Onshape einen erneut gesendeten Code nicht. NIT-CAD nahm dann
  stillschweigend das vorhandene Feature und zeigte das alte Bauteil. Jetzt prüft NIT-CAD, ob der Code wirklich
  angekommen ist, und sendet ihn sonst einmal nach. Ein fremdes Feature wird nie mehr genommen. Bei einem neuen
  Feature-Namen wird das alte Feature gelöscht, damit nur ein Bauteil im Part Studio bleibt.
- Meldungen zum fehlenden Onshape-Schlüssel nennen jetzt **⚙ Optionen** (so heißt der Knopf links) statt
  „Einstellungen“.
- Das Anleitungsbild „Von Onshape berechnet“ zeigt die neuen Leisten.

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

[Unveröffentlicht]: https://github.com/teacherrust/NIT-CAD/compare/v1.6.0...HEAD
[1.6.0]: https://github.com/teacherrust/NIT-CAD/compare/v1.5.0...v1.6.0
[1.5.0]: https://github.com/teacherrust/NIT-CAD/compare/v1.4.0...v1.5.0
[1.4.0]: https://github.com/teacherrust/NIT-CAD/compare/v1.3.2...v1.4.0
[1.3.2]: https://github.com/teacherrust/NIT-CAD/compare/v1.3.1...v1.3.2
[1.3.1]: https://github.com/teacherrust/NIT-CAD/compare/v1.3.0...v1.3.1
[1.3.0]: https://github.com/teacherrust/NIT-CAD/compare/v1.2.1...v1.3.0
[1.2.1]: https://github.com/teacherrust/NIT-CAD/compare/v1.2.0...v1.2.1
[1.2.0]: https://github.com/teacherrust/NIT-CAD/compare/v1.1.3...v1.2.0
[1.1.3]: https://github.com/teacherrust/NIT-CAD/compare/v1.1.2...v1.1.3
[1.1.2]: https://github.com/teacherrust/NIT-CAD/compare/v1.1.0...v1.1.2
[1.1.0]: https://github.com/teacherrust/NIT-CAD/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/teacherrust/NIT-CAD/releases/tag/v1.0.0
