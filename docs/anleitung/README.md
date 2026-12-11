**Anleitung:** Übersicht · [Einrichtung](einrichtung.md) · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [OpenSCAD](openscad.md) · [Onshape](onshape.md) · [FEM](fem.md) ·
[Sicherheit](sicherheit.md) · [Lehrkräfte](lehrkraefte.md)

# So funktioniert NIT-CAD

Du beschreibst der KI im Chat ein Bauteil, zum Beispiel einen Schlüsselanhänger. Die KI schreibt den Code dafür.
NIT-CAD übernimmt den Code, rechnet ihn mit einem echten CAD-Programm und zeigt dir sofort den 3D-Körper.
Danach änderst du Maße mit Schiebereglern, druckst das Teil aus oder prüfst mit [FEM](fem.md), ob es hält.

> Dieselbe Anleitung steht in NIT-CAD unter **📖 Anleitung**. Dort laden Knöpfe die Beispiele direkt in den
> richtigen Reiter.

![Das Fenster von NIT-CAD mit nummerierten Bereichen](../../app/anleitung/img/ueberblick.png?v=1.2.0)

| Nr. | Bereich | Wozu? |
|---|---|---|
| 1 | **Leiste ganz links** | Wählt, was rechts zu sehen ist: 💬 KI-Chat, 🌐 Browser, 📖 Anleitung. Ein zweiter Klick blendet die rechte Seite aus. Unten: 🎓 Lehrkräfte, ❓ Hilfe, ⚙ Optionen. |
| 2 | **Werkzeugleiste** | 📁 Datei ganz links (Speichern, STL/STEP), daneben ▶ Berechnen, 📋 Einfügen, 💬 An Chat, ☁️ Onshape und 🧩 im CAD-Programm öffnen. |
| 3 | **Reiter** | Ein Reiter je CAD-Programm: FreeCAD, SolidCraft, PythonSCAD, OpenSCAD, Onshape. Jeder Reiter merkt sich seinen eigenen Code. Rechts daneben: **Auto-Übernahme** und **Live**. |
| 4 | **3D-Ansicht** | Linke Maustaste: drehen · rechte Maustaste: verschieben · Mausrad: zoomen. Unten links stehen die Maße. |
| 5 | **Code · Parameter · Verlauf · Meldungen · FEM** | Der Code, die Schieberegler, alle früheren Versionen, Fehlermeldungen und die Festigkeitsrechnung. |
| 6 | **Rechte Seite** | Der KI-Chat (AIS.chat), ein Browser oder die Anleitung. |

## Der Ablauf in sechs Schritten

1. **Reiter wählen.** Welches Programm passt? Die Tabelle unten hilft. Für den Einstieg eignen sich FreeCAD und
   OpenSCAD.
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
   Auto-Übernahme eingeschaltet, reicht auch das Kopieren. FreeCAD- und PythonSCAD-Code wird erst nach einem Klick
   auf **▶ Ausführen** gerechnet (siehe [Sicherheit](sicherheit.md)).

   ![Codeblock im Chat mit dem Knopf „In CAD übernehmen“](../../app/anleitung/img/chat_knopf.png?v=1.2.0)

5. **Ansehen, Maße ändern, verbessern.**
   - Im Reiter **Parameter** stehen Schieberegler für alle Maße.
   - Größere Änderungen wünschst du dir im Chat, zum Beispiel: „Mach den Griff 2 mm breiter.“
   - Bei einer Fehlermeldung klickst du auf **Fehler an Chat senden**. Die KI bekommt die Meldung und korrigiert
     ihren Code.
   - **Verstehen statt nur kopieren:** Rechtsklick auf eine Zeile im Code (oder mehrere markieren) →
     **💬 Erklär mir das**. Die KI erklärt genau diese Zeilen, ohne neuen Code zu schreiben.
6. **Weitergeben.**
   - **📁 Datei → STL exportieren** für den 3D-Drucker.
   - **STEP** für andere CAD-Programme.
   - **🧩 In FreeCAD öffnen** bzw. **In SolidCraft öffnen**, um mit der Maus weiterzuarbeiten.
   - Jede berechnete Version landet automatisch im **Verlauf**.
   - **📁 Datei → 📦 Abgabe-Paket erstellen** packt Code, Modell, ein Bild und auf Wunsch den Verlauf mit deinem
     Namen in eine ZIP-Datei, zum Beispiel für Moodle ([mehr](lehrkraefte.md#abgabe-paket)).

## Welcher Reiter für was?

| Reiter | Sprache | Gut für | STEP | FEM |
|---|---|---|:---:|:---:|
| [FreeCAD](freecad.md) | Python-Skript (Arbeitsbereich Part) | technische Teile, Rundungen, Weitergabe an andere CAD-Programme | ✔ | ✔ |
| [SolidCraft](solidcraft.md) | Liste von Konstruktionsbefehlen (JSON) | Arbeitsweise wie im „großen“ CAD: Skizze, Extrusion, Bohrung | ✔ | ✔ |
| [PythonSCAD](pythonscad.md) | Python mit OpenSCAD-Körpern | Informatik: Schleifen, Listen, Funktionen | – | – |
| [OpenSCAD](openscad.md) | OpenSCAD | Einstieg ab Klasse 7, 3D-Druck | – | – |
| [Onshape](onshape.md) | FeatureScript | Cloud-CAD, API-Schlüssel nötig | (✔) | – |

## Das Beispiel: Einkaufswagenchip

Alle Reiter verwenden dasselbe Beispiel: einen Chip in der Größe einer 1-Euro-Münze, damit er in den
Einkaufswagen passt. Dazu kommen ein Griff mit Öse für den Schlüsselring und die eigenen Initialen in einer
Mulde. So lassen sich die fünf Programme direkt vergleichen.

Die Idee stammt aus dem Lernbaustein *CAD 1 – Einfache Körper erstellen* von Frank Trittler und Kolja Meyer
([cad1-os.nwt-online.de](https://cad1-os.nwt-online.de)). Die Beispieldateien liegen in
[`app/beispiele`](../../app/beispiele).
