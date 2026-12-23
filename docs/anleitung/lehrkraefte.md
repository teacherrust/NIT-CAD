**Anleitung:** [Übersicht](README.md) · [Einrichtung](einrichtung.md) · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [OpenSCAD](openscad.md) · [Onshape](onshape.md) · [FEM](fem.md) · [Aufgaben](aufgaben.md) ·
[Sicherheit](sicherheit.md) · Lehrkräfte · [English](en/lehrkraefte.md)

# Für Lehrkräfte

> **Zum Weitergeben:** Die [Kurzvorstellung als PDF](../NIT-CAD_Kurzvorstellung.pdf) zeigt NIT-CAD auf einer
> Seite, mit QR-Code zum Download. Gut für die Fachschaft oder die Schul-IT.

## Unterrichtsideen

| Stufe, Fach | Reiter | Idee |
|---|---|---|
| ab Klasse 7, Technik/NwT | OpenSCAD | Einkaufswagenchip, Namensschild, Stifthalter. Die KI schreibt, die Klasse ändert mit Reglern und druckt. |
| ab Klasse 7, Technik/NwT | alle | Flache Teile für den Lasercutter: Schlüsselanhänger, Steckverbindungen, Gehäuse aus 3-mm-Sperrholz. → [Lasercutter](README.md#lasercutter-umriss-als-svg-oder-dxf) |
| Mittelstufe, Informatik | PythonSCAD | Schleifen und Funktionen: ein Chip für jeden Namen der Klasse, Muster mit Zufall. |
| Mittel-/Oberstufe, NwT | FreeCAD, SolidCraft | Technische Teile mit Rundungen und Bohrungen, STEP-Austausch mit Onshape. |
| Oberstufe, Physik/NwT | FEM | Biegebalken nachrechnen, Werkstoffe vergleichen, Kerbwirkung, Leichtbau. → [FEM](fem.md) |
| CAD-Kurs | Onshape | FeatureScript und die Feature-Historie eines Industrie-CAD. |

## AIS.chat-Dialogpartner

Unter **🎓 Lehrkräfte** (links unten) gibt es fünf Vorlagen:

| Vorlage | Wofür |
|---|---|
| Konstruktionspartner – FreeCAD | Python-Skript im professionellen CAD, Rundungen, STEP, FEM |
| Konstruktionspartner – SolidCraft | parametrisches CAD mit Skizze, Extrusion und Zeitleiste; JSON-Befehle; STEP, FEM |
| Konstruktionspartner – PythonSCAD | Informatik: Variablen, Schleifen und Funktionen |
| Konstruktionspartner – OpenSCAD | einfacher Einstieg ab Klasse 7; die KI schreibt, die Klasse passt mit Reglern an |
| Konstruktionspartner – Onshape | FeatureScript, Feature-Historie, Arbeit im Industrie-CAD |

### Fertige Dialogpartner in AIS.chat

Diese Dialogpartner sind schon in AIS.chat eingerichtet:

| Dialogpartner | Link |
|---|---|
| Free – deine CAD-Konstrukteurin (FreeCAD) | [in AIS.chat öffnen](https://app.ais-chat.schule/characters/74a7e78d-ef0f-409b-ac15-618fabcdebb1) |
| Kim – deine CAD-Konstrukteurin (SolidCraft) | [in AIS.chat öffnen](https://app.ais-chat.schule/characters/7f9043e2-c4bf-409a-9704-bdabdada3129) |
| Ronja – deine CAD-Konstrukteurin (PythonSCAD) | [in AIS.chat öffnen](https://app.ais-chat.schule/characters/648dca8d-701c-4200-9db8-d71588d94a00) |
| Ranya – deine CAD-Konstrukteurin (OpenSCAD) | [in AIS.chat öffnen](https://app.ais-chat.schule/characters/d432513e-0436-4817-886d-34b3a5a517ef) |
| Helene – deine CAD-Konstrukteurin (Onshape) | [in AIS.chat öffnen](https://app.ais-chat.schule/characters/c089f04e-0145-4cc4-9ebe-6b23236d37c7) |

> **Hinweis:** Sie müssen in dem Browser, in dem Sie den Link öffnen, bei AIS.chat als Lehrkraft angemeldet sein.
> Sind Sie nicht angemeldet, sehen Sie nach dem Klick nur das Anmeldefenster für Schülerinnen und Schüler. In
> NIT-CAD öffnen Sie die Dialogpartner unter **🎓 Lehrkräfte → Fertig in AIS.chat öffnen: …** oder im
> Vorlagen-Fenster mit **In AIS.chat öffnen**. Beides öffnet Ihren Standard-Browser.

**Warum ein Bot je Werkzeug und nicht einer für alles?** Es sind fünf verschiedene Sprachen. Ein Bot, der nur
eine davon kennt, vermischt sie nicht, braucht eine kürzere Anweisung und schreibt deutlich zuverlässigeren
Code. Die Klasse bekommt nur den Link zu dem Werkzeug, mit dem sie gerade arbeitet. NIT-CAD erkennt die Sprache
am Code und wechselt den Reiter selbst.

**Bilingualer Unterricht:** Stellen Sie NIT-CAD unter **⚙ Optionen → Sprache / Language** auf *English* um. Dann sind auch
die Beispiele, die Aufgaben, die Start-Anweisungen und die fünf Vorlagen englisch, und die KI antwortet auf Englisch. Die
fertigen Dialogpartner in der Tabelle oben antworten auf Deutsch. Für englische legen Sie mit der englischen Vorlage einen
eigenen Dialogpartner an:

**So richten Sie einen Dialogpartner ein:**

1. In NIT-CAD **🎓 Lehrkräfte → Dialogpartner: …** wählen. Das Vorlagen-Fenster bleibt offen.
2. Rechts in AIS.chat als Lehrkraft anmelden → **Dialogpartner** → neuen Dialogpartner erstellen.
3. Die Felder der Vorlage nacheinander mit **Kopieren** übernehmen und in das gleichnamige Feld einfügen:
   **Name des Dialogpartners**, **Kurzbeschreibung** (höchstens 500 Zeichen), **Instruktionen** (höchstens
   50.000 Zeichen) und **Einstiegsfrage**. Das Vorlagen-Fenster zeigt bei jedem Feld die Zeichenzahl.
4. Als **Sprachmodell** ein großes Modell wählen, z. B. Claude Sonnet 5.5. Es schreibt deutlich zuverlässigeren
   Code.
5. Selbst testen, z. B. mit „ein Schlüsselanhänger mit Loch“.
6. **Dialogpartner teilen**: Link oder QR-Code an die Klasse geben, Laufzeit und Punkte-Budget festlegen.

Die Instruktionen sind wie das Beispiel in AIS.chat gegliedert: Simulierte Person, Zielgruppe, Kontext,
Verhalten. Danach folgen eine Befehlsreferenz für das Werkzeug, Regeln für den 3D-Druck, typische
Fehlermeldungen und ein vollständiges Beispiel. Befehle und Beispiele sind mit den echten Programmen geprüft,
bei Onshape die Grundbausteine live und der Rest nach der Onshape-Dokumentation.
Sie liegen auch als Textdateien im Ordner [app/dialogpartner](../../app/dialogpartner).
Wird eine Vorlage verbessert (das steht im [CHANGELOG](../../CHANGELOG.md)), kopieren Sie im fertigen
Dialogpartner nur das Feld **Instruktionen** neu.

Ohne Dialogpartner geht es auch: Die Schülerinnen und Schüler schicken mit **💬 An Chat → Start-Anweisung für …**
eine fertige Anweisung an einen normalen Chat.

## Abgabe-Paket

Mit **📁 Datei → 📦 Abgabe-Paket erstellen** geben Schülerinnen und Schüler ihre Konstruktion ab. Sie tragen
Name, Klasse, Aufgabe und einen Kommentar ein und wählen, was ins Paket soll. Heraus kommt eine ZIP-Datei,
z. B. `Abgabe_Lena_Meier_9b_FreeCAD_2026-12-11.zip`, die sie in Moodle oder einer anderen Plattform hochladen.
Gespeichert wird sie in `Dokumente\NIT-CAD\Abgaben`.

| Datei im Paket | Inhalt |
|---|---|
| `uebersicht.html` | Eine Seite für den Browser mit Name, Aufgabe, Maßen, Bild, Code und allen Fassungen aus dem Verlauf. Mit einem Klick auf eine Fassung erscheint ihr Code. Die Bilder stecken in der Seite selbst. |
| `info.txt` | Die Angaben als Text |
| `code.py`, `code.scad`, … | der aktuelle Code |
| `modell.stl`, `modell.step` | das Modell zum Drucken oder Weiterbearbeiten (STEP nur FreeCAD und SolidCraft) |
| `ansicht.png` | Bild der 3D-Ansicht |
| `lernprotokoll.pdf` | Das Lernprotokoll zum Ausdrucken oder Abheften: Angaben, eigene Gedanken, Bild, alle Fassungen mit Vorschaubild und den geänderten Codezeilen (+/−), am Ende der fertige Code. Voreingestellt. |
| `zeichnung.pdf` | Die technische Zeichnung in drei Ansichten mit Maßen (nur wenn angekreuzt) |
| `verlauf/` | alle Fassungen mit Vorschaubildern |

Passt das Modell nicht zum Code, steht ein Hinweis in der Übersicht. Das ist etwa der Fall, wenn der Code nach der
letzten Berechnung geändert wurde oder einen Fehler hat. Der Verlauf zeigt, wie die Konstruktion entstanden ist:
Wie oft wurde nachgebessert, was kam aus dem Chat, was wurde mit den Reglern geändert?

## Aufgabensammlung

Die [Aufgabensammlung](aufgaben.md) (in NIT-CAD unter 📖 Anleitung → Aufgaben) hat neun Aufgaben in drei Stufen,
vom Namensschild bis zum Regalwinkel mit FEM. Jede Aufgabe nennt Lernziel, Maße und Kontrollwerte, hat Hilfen zum
Aufklappen und eine Musterlösung. In NIT-CAD lädt ein Knopf die Lösung in den richtigen Reiter; die Dateien liegen
in [`app/beispiele`](../../app/beispiele) (`aufgabe1_…` bis `aufgabe9_…`).

## Schulrechner einrichten

- **Windows:** Am einfachsten mit dem Installer `NIT-CAD-Setup-<version>.exe` von der Releases-Seite. Er lässt
  sich auch still auf viele Rechner verteilen, siehe [Installer für die Schul-IT](einrichtung.md#installer-für-die-schul-it).
- Alternativ den NIT-CAD-Ordner auf ein Netzlaufwerk oder auf jeden Rechner kopieren. Siehe [Einrichtung](einrichtung.md).
- Den Ordner `tools` einmal mit den portablen CAD-Programmen füllen (❓ Hilfe → CAD-Programme) und mitkopieren.
  Dann muss im Unterricht nichts geladen werden.
- Für Onshape einen Schul-Account mit eigenem API-Schlüssel verwenden. Den Aufrufzähler zeigt die Statusleiste
  (2.500 Aufrufe pro Jahr bei Education-Konten).
- Sicherheitseinstellungen: siehe [Sicherheit](sicherheit.md).
- 3D-Drucker: NIT-CAD findet die üblichen Slicer selbst (PrusaSlicer, Cura, Bambu Studio, OrcaSlicer, Creality Print,
  FlashPrint und weitere). Welcher am Knopf 🖨 voreingestellt ist, legt die Schul-IT mit `"slicer"` in der
  `config.json` fest, siehe [Slicer für den 3D-Drucker der Schule](einrichtung.md#installer-für-die-schul-it).
- Updates: NIT-CAD meldet neue Versionen. Auf verwalteten Rechnern stellt die Schul-IT die Suche mit einer
  Vorgabe ab, siehe [Updates](einrichtung.md#updates).

## Datenschutz

- NIT-CAD selbst sammelt keine Daten und hat keinen eigenen Server.
- Der Chat läuft im eingebauten Browser auf der Seite, die unter ⚙ eingetragen ist (Standard: AIS.chat, mit
  einem Klick auch fobizz). Es gelten deren Bedingungen.
- Der Onshape-Reiter schickt den Code an das Onshape-Konto, dem der Schlüssel gehört.
- Alle anderen Reiter und die FEM rechnen auf dem eigenen Rechner.
- Die Update-Suche fragt höchstens einmal am Tag bei github.com nach der neuesten Version. Dabei überträgt
  NIT-CAD nur seine Versionsnummer und, wie bei jedem Aufruf einer Webseite, die IP-Adresse. Abschalten: ⚙ Optionen → Updates → *Nicht nach Updates suchen*.
- Das Abgabe-Paket entsteht auf dem eigenen Rechner. Hochgeladen wird es nur, wenn die Schülerin oder der Schüler
  es selbst tut.
