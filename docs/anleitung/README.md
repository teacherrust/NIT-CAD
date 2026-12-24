**Anleitung:** Übersicht · [Einrichtung](einrichtung.md) · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [Onshape](onshape.md) · [FEM](fem.md) · [Aufgaben](aufgaben.md) ·
[Sicherheit](sicherheit.md) · [Lehrkräfte](lehrkraefte.md) · [English](en/README.md)

# So funktioniert NIT-CAD

Du beschreibst der KI im Chat ein Bauteil, zum Beispiel einen Schlüsselanhänger. Die KI schreibt den Code dafür.
NIT-CAD übernimmt den Code, rechnet ihn mit einem echten CAD-Programm und zeigt dir sofort den 3D-Körper.
Danach änderst du Maße mit Schiebereglern, druckst das Teil aus oder prüfst mit [FEM](fem.md), ob es hält.

> Dieselbe Anleitung steht in NIT-CAD unter **📖 Anleitung**. Dort laden Knöpfe die Beispiele direkt in den
> richtigen Reiter.

![Das Fenster von NIT-CAD mit nummerierten Bereichen](../../app/anleitung/img/ueberblick.png?v=1.5.0)

| Nr. | Bereich | Wozu? |
|---|---|---|
| 1 | **Leiste ganz links** | Wählt, was rechts zu sehen ist: 💬 KI-Chat, 🌐 Browser, 📖 Anleitung. Ein zweiter Klick blendet die rechte Seite aus. Unten: 🎓 Lehrkräfte, ❓ Hilfe, ⚙ Optionen. |
| 2 | **Datei und Reiter** | 📁 Datei ganz links (Neu, Öffnen, Speichern, STL/STEP, 3D-Druck, Lasercutter, technische Zeichnung, Abgabe-Paket). Daneben ein Reiter je CAD-Programm: FreeCAD, SolidCraft, PythonSCAD, Onshape. Jeder Reiter merkt sich seinen eigenen Code. |
| 3 | **Knöpfe des Reiters** | Direkt unter dem aktiven Reiter: ▶ Berechnen, **Live** (beim Tippen neu berechnen), 💬 An Chat, ☁️ Onshape und 🧩 im CAD-Programm öffnen. |
| 4 | **3D-Ansicht** | Linke Maustaste: drehen · rechte Maustaste: verschieben · Mausrad: zoomen. Oben rechts: Ansichten und **📏 Messen**. Unten links stehen die Maße, unten rechts der Knopf **🖨** für den 3D-Drucker. |
| 5 | **Code · Parameter · Verlauf · Meldungen · FEM** | Der Code, die Schieberegler, alle früheren Versionen, Fehlermeldungen und die Festigkeitsrechnung. Über dem Code: ↶ Zurück, ↷ Vor, 📋 Einfügen, **Auto-Übernahme**, 📄 Kopieren und 💬 Erklär mir das. |
| 6 | **Rechte Seite** | Der KI-Chat (AIS.chat), ein Browser oder die Anleitung. |

## Der Ablauf in sechs Schritten

1. **Reiter wählen.** Welches Programm passt? Die Tabelle unten hilft. Für den Einstieg eignen sich
   PythonSCAD und FreeCAD.
2. **Die KI vorbereiten.** Die KI muss wissen, in welcher Sprache sie schreiben soll. Dafür gibt es zwei Wege:
   - Deine Lehrkraft hat einen Dialogpartner für dein Programm eingerichtet. Dann öffnest du einfach dessen Link.
   - Oder du klickst auf **💬 An Chat → Start-Anweisung für …**. NIT-CAD fügt dann eine fertige Anweisung in das
     Eingabefeld des Chats ein. Abschicken musst du sie selbst.
3. **Bauteil beschreiben**, möglichst mit Maßen in mm, zum Beispiel:
   > Ich möchte einen Einkaufswagenchip als Schlüsselanhänger konstruieren. Der Chip ist so groß wie eine
   > 1-Euro-Münze (Durchmesser 23,25 mm, 2,33 mm dick). Oben hat er eine 0,5 mm tiefe Mulde mit 2,5 mm Rand.
   > Seitlich hängt ein Griff mit einer Öse (10 mm) und einem 5-mm-Loch für den Schlüsselring, 20 mm von der Mitte
   > entfernt. In die Mulde kommen meine Initialen, 0,5 mm tief. Bitte alle Maße als Parameter.
4. **Code übernehmen.** Unter jedem Codeblock im Chat erscheint der Knopf **▶ In CAD übernehmen**. Ist die
   **Auto-Übernahme** (über dem Code) eingeschaltet, reicht auch das Kopieren. Sonst holt **📋 Einfügen** den
   kopierten Code. War der neue Code schlechter, bringt **↶ Zurück** den alten wieder. FreeCAD- und
   PythonSCAD-Code wird erst nach einem Klick auf **▶ Ausführen** gerechnet (siehe [Sicherheit](sicherheit.md)).

   ![Codeblock im Chat mit dem Knopf „In CAD übernehmen“](../../app/anleitung/img/chat_knopf.png?v=1.5.0)

5. **Ansehen, Maße ändern, verbessern.**
   - Im Reiter **Parameter** stehen Schieberegler für alle Maße.
   - Größere Änderungen wünschst du dir im Chat, zum Beispiel: „Mach den Griff 2 mm breiter.“
   - Bei einer Fehlermeldung klickst du auf **Fehler an Chat senden**. Die KI bekommt die Meldung und korrigiert
     ihren Code.
   - **Nachmessen:** Oben rechts in der 3D-Ansicht auf **📏 Messen** klicken, dann auf zwei Punkte des Körpers.
     NIT-CAD zeigt den Abstand und seine Anteile in X, Y und Z. Ecken rasten ein, so misst du genau von Kante zu
     Kante.
   - **Was ist neu im Code?** Schickt die KI eine verbesserte Fassung, sind die geänderten Zeilen **blau** markiert; ein
     rotes Dreieck am Rand zeigt, wo etwas gelöscht wurde. **▼ Nächste** springt zur nächsten Stelle, **Vorher / Nachher**
     stellt beide Fassungen untereinander. Im **Verlauf** zeigt ein Rechtsklick den Unterschied zwischen zwei Fassungen.
   - **Verstehen statt nur kopieren:** Zeilen im Code markieren und über dem Code auf **💬 Erklär mir das**
     klicken (oder Rechtsklick auf die Zeile). Die KI erklärt genau diese Zeilen, ohne neuen Code zu schreiben.
   - **Chat hängt?** Zeigt der Chat nur noch „Es ist leider ein Fehler aufgetreten“, hilft Neuladen nicht. Oben
     im Chat auf **🧹** (Chat zurücksetzen) klicken und neu anmelden, zum Beispiel mit dem Code deiner Klasse.
     Dann hast du einen neuen Chat. Dein Code links bleibt erhalten.
   - **Etwas geht nicht?** **❓ Hilfe → 🐞 Problem melden** stellt Version, System und Fehlermeldung zusammen, ohne deinen
     Namen. Kopiere den Bericht und gib ihn deiner Lehrkraft.
6. **Drucken, lasern, weitergeben.**
   - **🖨 An Cura** (oder ein anderer Slicer) unten rechts in der 3D-Ansicht öffnet das Modell direkt im Slicer
     deines 3D-Druckers ([mehr](#3d-drucker-und-lasercutter)).
   - **📁 Datei → ✂ Für den Lasercutter** speichert den Umriss als Zeichnung (SVG oder DXF).
   - **📁 Datei → 📐 Technische Zeichnung** zeichnet das Teil in drei Ansichten mit Maßen als PDF
     ([mehr](#technische-zeichnung)).
   - **📁 Datei → STL exportieren** speichert das Modell als Datei.
   - **STEP** für andere CAD-Programme.
   - **🧩 In FreeCAD öffnen** bzw. **In SolidCraft öffnen**, um mit der Maus weiterzuarbeiten.
   - Jede berechnete Version landet automatisch im **Verlauf**.
   - **📁 Datei → 📦 Abgabe-Paket erstellen** packt Code, Modell, ein Bild, ein Lernprotokoll als PDF und auf
     Wunsch den Verlauf mit deinem Namen in eine ZIP-Datei, zum Beispiel für Moodle
     ([mehr](lehrkraefte.md#abgabe-paket)).

> **Üben:** Die [Aufgabensammlung](aufgaben.md) hat neun Bauteile in drei Stufen, mit Kontrollmaßen, Hilfen und
> Musterlösungen.

## Welcher Reiter für was?

| Reiter | Sprache | Gut für | STEP | FEM |
|---|---|---|:---:|:---:|
| [FreeCAD](freecad.md) | Python-Skript (Arbeitsbereich Part) | technische Teile, Rundungen, Weitergabe an andere CAD-Programme | ✔ | ✔ |
| [SolidCraft](solidcraft.md) | Liste von Konstruktionsbefehlen (JSON) | Arbeitsweise wie im „großen“ CAD: Skizze, Extrusion, Bohrung | ✔ | ✔ |
| [PythonSCAD](pythonscad.md) | Python mit einfachen Grundkörpern | Einstieg ab Klasse 7, 3D-Druck, Informatik: Schleifen, Listen, Funktionen | – | – |
| [Onshape](onshape.md) | FeatureScript | Cloud-CAD, API-Schlüssel nötig | (✔) | – |

## 3D-Drucker und Lasercutter

### 3D-Drucker: mit einem Klick in den Slicer

Ein 3D-Drucker braucht ein Programm, das das Modell in dünne Schichten zerlegt: den **Slicer**. Ist ein Modell
berechnet, erscheint unten rechts in der 3D-Ansicht der Knopf **🖨 An …**, zum Beispiel **🖨 An Cura**. Ein Klick
speichert das Modell als STL-Datei im Ordner `3D-Druck` und öffnet es im Slicer. Dort wählst du Drucker, Material
und Stützen und startest den Druck.

NIT-CAD findet diese Slicer von selbst:

- **PrusaSlicer, UltiMaker Cura, Bambu Studio, OrcaSlicer, Creality Print, FlashPrint** (Flashforge)
- Orca-Flashforge, Creality Slicer, Anycubic Slicer, ElegooSlicer, QIDI Studio, Snapmaker Orca, Snapmaker Luban,
  SuperSlicer, ideaMaker, Simplify3D, MatterControl
- CHITUBOX und Lychee für Harzdrucker

Sind mehrere installiert, wählst du über den **Pfeil ▾** am Knopf, welcher es sein soll. NIT-CAD merkt sich die
Wahl. Fehlt dein Slicer, nimm **Anderes Programm wählen …** oder **Standardprogramm für STL-Dateien**.

**🔎 Druck-Check:** Vor dem Slicer prüft NIT-CAD das Modell. Passt es aufs Druckbett? Liegt es flach auf? Schwebt ein Teil in
der Luft? Gibt es **Überhänge**, also Flächen, die ohne Stützen in der Luft hängen? Dazu schätzt NIT-CAD Gewicht und
Filament. Ist alles in Ordnung, öffnet sich gleich der Slicer. Sonst erscheint ein Fenster mit Hinweisen, und die Überhänge
sind im 3D-Bild orange. Drucken darfst du trotzdem. Beim ersten Mal wählst du deinen Drucker aus; ist er nicht dabei, trägst
du die Größe des Druckbetts ein. Von Hand startest du die Prüfung mit **📁 Datei → 🔎 Druck-Check**.

> **Tipp:** Die Maße bleiben erhalten: 1 mm im Modell ist 1 mm im Slicer. Liegt das Teil im Slicer ungünstig,
> drehe es dort auf seine größte flache Seite.

### Lasercutter: Umriss als SVG oder DXF

Ein Lasercutter schneidet flache Platten aus Sperrholz, Pappe oder Acryl. Er braucht keinen Körper, sondern eine
Zeichnung mit den Schnittlinien. **📁 Datei → ✂ Für den Lasercutter (SVG, DXF)** (auch im Pfeil-Menü am Knopf 🖨)
macht daraus eine solche Zeichnung:

- **Umriss:** *Schnitt an einer Stelle* schneidet das Modell durch, wie mit einem Messer. *Schatten* nimmt den ganzen
  Umriss, so wie das Teil von oben einen Schatten wirft. Das ist richtig für Teile mit Schrägen oder Fasen.
- **Blickrichtung:** meist *von oben*. Für ein aufrecht konstruiertes Teil *von vorn* oder *von der Seite*.
- **Schnitt bei:** am besten in der Mitte der Platte (so ist es voreingestellt). Mit dem Regler verschiebst du die
  Stelle, die Vorschau zeigt den Umriss sofort.
- **Gravur (blau):** Ein zweiter Schnitt knapp unter der Oberseite findet Schrift und Vertiefungen. Sie kommen als
  blaue Linien in die Datei, der Laser graviert sie nur. Die Höhe schlägt NIT-CAD selbst vor.
- **Format:** **SVG** für die meisten Laserprogramme (LightBurn, Inkscape, xTool, Trotec Ruby), **DXF** für CAD-
  und ältere Laserprogramme (RDWorks, LaserCAD).

Schnittlinien sind rot, Gravurlinien blau, beide haarfein und in Millimetern. In der Datei steht zuerst die
Gravur, dann die Löcher, zuletzt die Außenkontur. So schneidet der Laser zuerst innen, und das Teil fällt erst am
Ende heraus. Leistung, Geschwindigkeit und Material stellst du im Programm des Lasercutters ein:

| Programm | Datei | Darauf achten |
|---|---|---|
| **LightBurn** | SVG oder DXF | Jede Farbe wird eine Ebene. Rot: Modus *Linie* zum Schneiden. Blau: *Füllen* graviert die Fläche, *Linie* nur den Umriss, beides mit wenig Leistung. Blau in der Ebenenliste nach oben, dann wird zuerst graviert. Innen vor außen ist voreingestellt. |
| **xTool Creative Space** | SVG | Fragt das Programm nach der Größe: die Originalgröße behalten. Jede Linienfarbe ist eine eigene Ebene; gearbeitet wird von oben nach unten. |
| **Trotec Ruby** | SVG | Welche Farbe geschnitten und welche graviert wird, steht in den Materialeinstellungen. Üblich ist Rot = Schneiden, Blau = Gravieren. Einmal mit der Lehrkraft prüfen. |
| **RDWorks, LaserCAD** | DXF | Jede Farbe wird eine Ebene. In der Ebenenliste Blau vor Rot schieben und für Blau wenig Leistung einstellen. |

> **Achtung:** Gelasert wird ein flacher Umriss. Schrägen und Rundungen gehen dabei verloren, Schrift und
> Vertiefungen bleiben nur als Gravur. Konstruiere fürs Lasern deshalb ein flaches Teil, so dick wie deine Platte,
> zum Beispiel 3 mm.

## Technische Zeichnung

**📁 Datei → 📐 Technische Zeichnung (PDF)** zeichnet das berechnete Modell so, wie du es im Technikunterricht
lernst: drei Ansichten auf einem A4-Blatt (Projektionsmethode 1 nach DIN ISO 5456-2).

- Oben links die **Vorderansicht**, darunter die **Draufsicht**, rechts daneben die **Seitenansicht von links**.
- **Maße:** die Gesamtmaße (Breite, Höhe, Tiefe), die Lage der Bohrungen vom linken bzw. unteren Rand aus, Stufen
  (zum Beispiel Wanddicke oder Fußhöhe) und die Durchmesser der Bohrungen (gleiche zusammengefasst, zum Beispiel
  „6× Ø10“). Gleiche Abstände stehen als Teilung da („7× 15 (=105)“), bei Sacklöchern die Tiefe („Ø10, 40 tief“).
  Dazu Mittellinien.
- **Rundungen, Fasen und Winkel:** Radien („4× R8“), Fasen („1×45°“) und schräge Kanten („30°“). Kommt eine Größe an
  vielen Kanten vor, steht sie nur einmal da und dazu ein Hinweis über dem Schriftfeld („Nicht bemaßte Rundungen R1“).
- Verdeckte Kanten gestrichelt. Wird es zu unübersichtlich, schaltest du sie ab.
- **Schnitt A–A:** Bei *Schnitt* wählst du die Vorder- oder die Seitenansicht. NIT-CAD schneidet das Teil durch und nimmt
  die vordere Hälfte weg: So sieht man, wie tief eine Bohrung ist und wie dick die Wände sind. Geschnittenes Material
  ist schraffiert, verdeckte Kanten entfallen. In der anderen Ansicht zeigen die Pfeile und Buchstaben **A**, wo
  geschnitten wird. NIT-CAD schlägt eine Stelle durch die Bohrungen vor, du kannst sie verschieben.
- Unten rechts das **Schriftfeld** mit Benennung, Name, Klasse, Datum und Maßstab. Den Maßstab wählt NIT-CAD selbst
  (zum Beispiel 1:1, 2:1 oder 1:2), du kannst ihn aber auch einstellen.

Ist FreeCAD installiert, rechnet es in den Reitern FreeCAD und SolidCraft die Kanten genau. In den anderen Reitern
zeichnet NIT-CAD die Kanten aus dem Dreiecksnetz und erkennt Kreise dabei selbst. Die Schnittansicht kommt immer aus
dem Dreiecksnetz.

> **Achtung:** Eine Automatik findet nicht jedes Maß. Bei Freiformen, Schrift und sich wiederholenden Mustern (zum
> Beispiel vielen Rippen) lässt NIT-CAD Maße weg. Prüfe deshalb: Steht alles auf dem Blatt, was man zum Bauen braucht?
> Fehlende Maße trägst du von Hand nach.

> **Tipp:** Drucke die PDF in **tatsächlicher Größe** (100 %), nicht „an Seite anpassen“. Nur dann stimmt der
> Maßstab, und du kannst auf dem Papier nachmessen.

## Das Beispiel: Einkaufswagenchip

Alle Reiter verwenden dasselbe Beispiel: einen Chip in der Größe einer 1-Euro-Münze, damit er in den
Einkaufswagen passt. Dazu kommen ein Griff mit Öse für den Schlüsselring und die eigenen Initialen in einer
Mulde. So lassen sich die vier Programme direkt vergleichen.

Die Idee stammt aus dem Lernbaustein *CAD 1 – Einfache Körper erstellen* von Frank Trittler und Kolja Meyer
([cad1-os.nwt-online.de](https://cad1-os.nwt-online.de)). Die Beispieldateien liegen in
[`app/beispiele`](../../app/beispiele).
