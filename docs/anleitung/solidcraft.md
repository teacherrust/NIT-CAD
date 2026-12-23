**Anleitung:** [Übersicht](README.md) · [Einrichtung](einrichtung.md) · [FreeCAD](freecad.md) · SolidCraft ·
[PythonSCAD](pythonscad.md) · [OpenSCAD](openscad.md) · [Onshape](onshape.md) · [FEM](fem.md) · [Aufgaben](aufgaben.md) ·
[Sicherheit](sicherheit.md) · [Lehrkräfte](lehrkraefte.md) · [English](en/solidcraft.md)

# Reiter SolidCraft

*Beispiel: Einkaufswagenchip als Schlüsselanhänger*

[SolidCraft](https://solidcraft.io) ist ein freies, parametrisches CAD-Programm, das man auch mit Befehlen
steuern kann. Die KI schreibt eine **Liste von Befehlen**: Parameter anlegen, Zylinder, Quader, Skizze, Text,
Extrusion. So arbeitet man auch in „großen“ CAD-Programmen, nur dort mit der Maus. Jeder Befehl ist ein Schritt
im Konstruktionsbaum. Das Ergebnis hat echte Flächen. Deshalb gehen **STEP**-Export und [FEM](fem.md).

> **In NIT-CAD:** 📖 Anleitung → SolidCraft → **▶ Beispiel laden und berechnen**

![Reiter SolidCraft mit dem Einkaufswagenchip](../../app/anleitung/img/solidcraft_modell.png?v=1.4.0)

## So sieht ein SolidCraft-Skript aus

Jede Zeile ist ein Befehl mit seinen Angaben. Zahlen dürfen Formeln mit Parametern sein, zum Beispiel
`"dicke - vertiefung"`. Ändert sich ein Parameter, passt sich alles an.

```json
{"command": "parameters.add",  "params": {"name": "dicke", "expression": "2.33 mm", "comment": "[1.5:0.01:4] Dicke"}}
{"command": "solid.cylinder",  "params": {"diameter": "durchmesser", "height": "dicke", "body_name": "Chip"}}
{"command": "solid.cylinder",  "params": {"diameter": "loch", "height": "dicke + 2 mm", "base": ["abstand", 0, -1], "operation": "cut"}}
{"command": "sketch.create",   "params": {"plane": "XY", "offset": "dicke - 2 * vertiefung"}}
{"command": "sketch.text",     "params": {"text": "CAD", "at": [0, 0], "height": "schrift", "align": "center"}}
{"command": "sketch.finish",   "params": {}}
{"command": "solid.extrude",   "params": {"distance": "vertiefung + 0.01 mm", "operation": "cut"}}
```

`"operation": "join"` fügt einen Körper hinzu, `"cut"` schneidet ihn heraus.

## Schritt für Schritt

### 1. Reiter wählen und die KI vorbereiten

Reiter **SolidCraft** → **💬 An Chat → Start-Anweisung für SolidCraft**, oder der Dialogpartner deiner
Lehrkraft. Die Anweisung enthält die wichtigsten SolidCraft-Befehle, damit die KI keine eigenen erfindet.

### 2. Das Bauteil beschreiben

> Konstruiere einen Einkaufswagenchip (Durchmesser 23,25 mm, Dicke 2,33 mm) mit 0,5 mm tiefer Mulde und 2,5 mm
> Rand. Seitlich ein 8 mm breiter Griff mit Öse (10 mm) und einem 5-mm-Loch für den Schlüsselring, 20 mm von der
> Mitte. In die Mulde die Initialen „CAD“, 5 mm hoch und 0,5 mm tief. Alle Maße als Parameter.

### 3. Übernehmen und ansehen

**▶ In CAD übernehmen** im Chat. SolidCraft-Skripte rechnet NIT-CAD sofort, denn sie bestehen nur aus
Konstruktionsbefehlen und nicht aus Programmcode. Im Reiter **Parameter** stehen die Regler aus den
`parameters.add`-Befehlen. Den Bereich setzt der `comment`, z. B. `"[10:1:200] Breite in mm"`.

![Parameter-Regler im Reiter SolidCraft](../../app/anleitung/img/solidcraft_regler.png?v=1.4.0)

### 4. Fehler finden

- Passt ein Befehl nicht, meldet NIT-CAD die **Nummer des Schritts** und markiert die Zeile dieses Befehls.
- **Fehler an Chat senden** gibt die Meldung an die KI weiter.
- JSON-Fehler meldet NIT-CAD schon vor dem Rechnen mit Zeilennummer, zum Beispiel ein vergessenes Komma.
  Kommentare (`//`) und überzählige Kommas, wie KI-Modelle sie gern schreiben, entfernt NIT-CAD selbst.

### 5. Weitergeben

- **🖨 An …** (unten rechts in der 3D-Ansicht): öffnet das Teil direkt im Slicer für den 3D-Drucker.
- **📁 Datei:** STL und 3MF für den 3D-Druck, STEP für andere CAD-Programme, SVG und DXF für den Lasercutter.
- **🧩 In SolidCraft öffnen:** speichert die Konstruktion als SolidCraft-Design (`.sc`) und öffnet sie in der
  SolidCraft-Oberfläche. Dort siehst du den Konstruktionsbaum und kannst mit der Maus weiterarbeiten.
- **FEM** (unten): [Festigkeit berechnen](fem.md).

## Gut zu wissen

- Befehle für Dateien, Programm und Einstellungen (`file.…`, `doc.…`, `settings.…`, `plugin.…`) sind gesperrt.
  Speichern und Exportieren übernimmt NIT-CAD. Lehrkräfte können sie unter **⚙ Optionen → Sicherheit**
  freigeben.
- Die eingebaute Schrift (Liberation Sans) gibt es nur normal, nicht fett.
- SolidCraft selbst rechnet keine FEM. NIT-CAD macht das mit FreeCAD, aus der STEP-Datei des Modells.

<details>
<summary><b>Der komplette Beispiel-Code</b> (<a href="../../app/beispiele/chip_solidcraft.json">app/beispiele/chip_solidcraft.json</a>)</summary>

<!--BEISPIEL:chip_solidcraft.json-->
```json
{"commands": [
  {"command": "parameters.add", "params": {"name": "durchmesser", "expression": "23.25 mm", "comment": "[20:0.05:30] Durchmesser des Chips in mm (1-€-Münze: 23,25)"}},
  {"command": "parameters.add", "params": {"name": "dicke", "expression": "2.33 mm", "comment": "[1.5:0.01:4] Dicke in mm (1-€-Münze: 2,33)"}},
  {"command": "parameters.add", "params": {"name": "rand", "expression": "2.5 mm", "comment": "[1:0.5:5] Breite des Rands um die Vertiefung in mm"}},
  {"command": "parameters.add", "params": {"name": "vertiefung", "expression": "0.5 mm", "comment": "[0.2:0.1:1] Tiefe der Vertiefung in mm"}},
  {"command": "parameters.add", "params": {"name": "abstand", "expression": "20 mm", "comment": "[15:1:40] Abstand Chip-Mitte bis Öse-Mitte in mm"}},
  {"command": "parameters.add", "params": {"name": "oese", "expression": "10 mm", "comment": "[6:0.5:16] Außendurchmesser der Öse in mm"}},
  {"command": "parameters.add", "params": {"name": "loch", "expression": "5 mm", "comment": "[2:0.5:8] Loch für den Schlüsselring in mm"}},
  {"command": "parameters.add", "params": {"name": "steg", "expression": "8 mm", "comment": "[4:0.5:12] Breite des Griffs in mm"}},
  {"command": "parameters.add", "params": {"name": "schrift", "expression": "5 mm", "comment": "[3:0.5:8] Höhe der Buchstaben in mm"}},
  {"command": "solid.cylinder", "params": {"diameter": "durchmesser", "height": "dicke", "base": [0, 0, 0], "body_name": "Chip"}},
  {"command": "solid.box", "params": {"length": "abstand - durchmesser / 2 + rand", "width": "steg", "height": "dicke", "corner": ["durchmesser / 2 - rand", "-steg / 2", 0], "operation": "join"}},
  {"command": "solid.cylinder", "params": {"diameter": "oese", "height": "dicke", "base": ["abstand", 0, 0], "operation": "join"}},
  {"command": "solid.cylinder", "params": {"diameter": "durchmesser - 2 * rand", "height": "1 mm", "base": [0, 0, "dicke - vertiefung"], "operation": "cut"}},
  {"command": "solid.cylinder", "params": {"diameter": "loch", "height": "dicke + 2 mm", "base": ["abstand", 0, -1], "operation": "cut"}},
  {"command": "sketch.create", "params": {"plane": "XY", "offset": "dicke - 2 * vertiefung"}},
  {"command": "sketch.text", "params": {"text": "CAD", "at": [0, 0], "height": "schrift", "align": "center", "vertical_align": "middle"}},
  {"command": "sketch.finish", "params": {}},
  {"command": "solid.extrude", "params": {"distance": "vertiefung + 0.01 mm", "operation": "cut"}}
]}
```
<!--/BEISPIEL-->

</details>
