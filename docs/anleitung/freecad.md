**Anleitung:** [Übersicht](README.md) · [Einrichtung](einrichtung.md) · FreeCAD · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [OpenSCAD](openscad.md) · [Onshape](onshape.md) · [FEM](fem.md) · [Aufgaben](aufgaben.md) ·
[Sicherheit](sicherheit.md) · [Lehrkräfte](lehrkraefte.md) · [English](en/freecad.md)

# Reiter FreeCAD

*Beispiel: Einkaufswagenchip als Schlüsselanhänger*

Die KI schreibt ein kurzes Python-Skript für [FreeCAD](https://www.freecad.org). NIT-CAD lässt FreeCAD im
Hintergrund rechnen. Das Ergebnis ist ein echtes CAD-Modell mit Flächen und Kanten. Deshalb klappen hier
Kantenrundungen, der Export als **STEP** (für Onshape und andere CAD-Programme) und die [FEM](fem.md).

> **In NIT-CAD:** 📖 Anleitung → FreeCAD → **▶ Beispiel laden und berechnen**

![Reiter FreeCAD mit dem Einkaufswagenchip](../../app/anleitung/img/freecad_modell.png?v=1.4.0)

## Schritt für Schritt

### 1. Reiter wählen und die KI vorbereiten

Klicke oben auf den Reiter **FreeCAD**. Nutze den Dialogpartner deiner Lehrkraft. Oder klicke auf **💬 An Chat →
Start-Anweisung für FreeCAD** und schicke die Anweisung im Chat ab. Die KI weiß dann: Sie soll ein
FreeCAD-Skript schreiben, alle Maße als Parameter angeben und am Ende `Part.show(...)` aufrufen.

### 2. Das Bauteil beschreiben

> Konstruiere einen Einkaufswagenchip als Schlüsselanhänger. Der Chip ist so groß wie eine 1-Euro-Münze:
> Durchmesser 23,25 mm, Dicke 2,33 mm. Oben eine 0,5 mm tiefe Mulde mit 2,5 mm Rand. Seitlich ein 8 mm breiter Griff
> mit runder Öse (Durchmesser 10 mm) und einem 5-mm-Loch für den Schlüsselring. Der Lochmittelpunkt liegt 20 mm von
> der Chipmitte entfernt. In die Mulde kommen die Initialen „CAD“, 0,5 mm tief. Alle Kanten 0,5 mm abrunden. Bitte
> alle Maße als Parameter.

Warum 23,25 mm? Der Chip ersetzt im Einkaufswagen eine 1-Euro-Münze und muss deshalb genau so groß sein.

### 3. Code übernehmen – und prüfen

Klicke im Chat unter dem Code auf **▶ In CAD übernehmen**. Der Code steht jetzt links im Reiter **Code**. Weil
ein FreeCAD-Skript echtes Python ist, rechnet NIT-CAD es noch nicht sofort. Zuerst erscheint die **gelbe
Leiste**:

![Gelbe Leiste: Code erst prüfen, dann ausführen](../../app/anleitung/img/freecad_pruefen.png?v=1.4.0)

- Schau kurz über den Code. Steht oben nur `import FreeCAD` und `import Part`, und danach kommen Zahlen und
  Körper? Dann klicke auf **▶ Ausführen**.
- Wird die Leiste **rot**, hat NIT-CAD verdächtige Befehle gefunden, zum Beispiel `os.remove` oder
  `subprocess`. Die braucht ein Bauteil nie. Frag dann im Chat nach, wozu sie dienen.

### 4. Ansehen und Maße ändern

Drehe den Chip mit der Maus. Unten links stehen Breite × Tiefe × Höhe. Im Reiter **Parameter** steht für jede
Zahl ein Regler, wenn sie im Code einen Kommentar wie `# [20:0.05:30]` hat. Die drei Zahlen bedeuten: kleinster
Wert, Schrittweite, größter Wert. Nach dem Verschieben rechnet NIT-CAD sofort neu, und die Zeile im Code ändert
sich mit.

![Reiter Parameter mit Schiebereglern](../../app/anleitung/img/freecad_regler.png?v=1.4.0)

### 5. Weiterentwickeln

Wünsch dir Änderungen im Chat, zum Beispiel:

> Mach statt der Initialen ein Herz in die Mulde.

> Der Griff soll zur Öse hin schmaler werden.

Hast du vorher Regler verschoben, schick der KI zuerst **💬 An Chat → Aktuellen Code senden**. Sonst arbeitet sie
mit den alten Maßen weiter. Kommt eine Fehlermeldung, klicke auf **Fehler an Chat senden**.

### 6. Drucken, weitergeben, prüfen

- **🖨 An …** (unten rechts in der 3D-Ansicht): öffnet das Teil direkt im Slicer für den 3D-Drucker.
  **📁 Datei → STL exportieren** speichert es als Datei.
- **📁 Datei → ✂ Für den Lasercutter**: Umriss als SVG oder DXF für flache Teile, siehe
  [3D-Drucker und Lasercutter](README.md#3d-drucker-und-lasercutter).
- **📁 Datei → STEP exportieren**: für Onshape, Fusion, SolidWorks … Direkt nach Onshape geht es mit
  **☁ Onshape → Aktuelles Modell nach Onshape senden**.
- **🧩 In FreeCAD öffnen**: Öffnet das Teil in der FreeCAD-Oberfläche zum Weiterbearbeiten mit der Maus.
- **FEM** (unten): Hält die Öse, wenn jemand am Schlüsselbund zieht? → [FEM](fem.md)

## Gut zu wissen

- Die KI sollte den Arbeitsbereich **Part** verwenden: `Part.makeBox`, `makeCylinder`, `fuse`, `cut`,
  `makeFillet`. Skizzen mit Constraints (Sketcher) sind für die KI fehleranfälliger.
- Rundungen macht man am besten zum Schluss: `teil.makeFillet(0.5, teil.Edges)`. Ist der Radius zu groß für
  eine Kante, meldet FreeCAD einen Fehler. Dann den Radius verkleinern.
- Für Schrift gibt es `Part.makeWireString` mit einer Schriftdatei. Das Beispiel nimmt die Schrift, die
  FreeCAD selbst mitbringt.
- FreeCAD rechnet ohne Oberfläche, deshalb gehen Befehle mit `FreeCADGui` hier nicht.

<details>
<summary><b>Der komplette Beispiel-Code</b> (<a href="../../app/beispiele/chip_freecad.py">app/beispiele/chip_freecad.py</a>)</summary>

<!--BEISPIEL:chip_freecad.py-->
```python
# Einkaufswagenchip mit Öse für den Schlüsselring – FreeCAD (Python-Skript, Arbeitsbereich Part)
# Idee: Lernbaustein „CAD 1 – Einfache Körper erstellen“ (F. Trittler, K. Meyer), cad1-os.nwt-online.de
# Maße wie eine 1-€-Münze, damit der Chip in den Einkaufswagen passt.
import FreeCAD as App
import Part

durchmesser = 23.25  # [20:0.05:30] Durchmesser des Chips in mm (1-€-Münze: 23,25)
dicke = 2.33  # [1.5:0.01:4] Dicke in mm (1-€-Münze: 2,33)
rand = 2.5  # [1:0.5:5] Breite des Rands um die Vertiefung in mm
vertiefung = 0.5  # [0.2:0.1:1] Tiefe der Vertiefung in mm
abstand = 20  # [15:1:40] Abstand Chip-Mitte bis Öse-Mitte in mm
oese = 10  # [6:0.5:16] Außendurchmesser der Öse in mm
loch = 5  # [2:0.5:8] Loch für den Schlüsselring in mm
steg = 8  # [4:0.5:12] Breite des Griffs in mm
rundung = 0.5  # [0:0.1:1] Radius der Kantenrundung in mm (0 = keine)
schrift = 5  # [3:0.5:8] Höhe der Buchstaben in mm
initialen = "CAD"

V = App.Vector

# 1. Chip, 2. Griff aus Rechteck und Kreis
chip = Part.makeCylinder(durchmesser / 2, dicke)
griff = Part.makeBox(abstand - durchmesser / 2 + rand, steg, dicke, V(durchmesser / 2 - rand, -steg / 2, 0))
oese_koerper = Part.makeCylinder(oese / 2, dicke, V(abstand, 0, 0))
teil = chip.fuse([griff, oese_koerper]).removeSplitter()

# Außenkanten runden (vor dem Ausschneiden, dann bleibt es einfach)
if rundung > 0:
    teil = teil.makeFillet(rundung, teil.Edges)

# 3. Vertiefung, 4. Loch für den Ring
mulde = Part.makeCylinder(durchmesser / 2 - rand, 1, V(0, 0, dicke - vertiefung))
ringloch = Part.makeCylinder(loch / 2, dicke + 2, V(abstand, 0, -1))
teil = teil.cut([mulde, ringloch])

# 5. Initialen: Schrift von FreeCAD (osifont), 0,5 mm tief in den Boden der Vertiefung
schriftart = App.getResourceDir() + "Mod/TechDraw/Resources/fonts/osifont-lgpl3fe.ttf"
zeichen = Part.makeWireString(initialen, schriftart, schrift, 0)
flaechen = [Part.Face(drahte, "Part::FaceMakerBullseye") for drahte in zeichen if drahte]
if flaechen:
    text = Part.makeCompound(flaechen)
    text.scale(schrift / text.BoundBox.YLength)       # genau „schrift“ mm hoch
    mitte = text.BoundBox.Center
    text.translate(V(-mitte.x, -mitte.y, dicke - 2 * vertiefung))
    teil = teil.cut(text.extrude(V(0, 0, vertiefung + 0.01)))

Part.show(teil, "Einkaufswagenchip")
```
<!--/BEISPIEL-->

</details>
