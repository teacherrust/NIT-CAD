**Anleitung:** [Übersicht](README.md) · [Einrichtung](einrichtung.md) · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
PythonSCAD · [Onshape](onshape.md) · [FEM](fem.md) · [Aufgaben](aufgaben.md) ·
[Sicherheit](sicherheit.md) · [Lehrkräfte](lehrkraefte.md) · [English](en/pythonscad.md)

# Reiter PythonSCAD

*Beispiel: Einkaufswagenchip als Schlüsselanhänger*

In [PythonSCAD](https://pythonscad.org) baust du Körper mit Python. Es gibt einfache Grundkörper (`cube`, `cylinder`,
`sphere`, `text`): `.translate()` verschiebt sie, `|` vereinigt sie, `-` zieht ab. Das reicht für erstaunlich viele
Teile. Der Code ist kurz und gut lesbar, ideal für den **Einstieg** und den **3D-Druck**.

Dazu kommt alles, was Python kann: Schleifen, Listen, Funktionen, Zufall. Das passt gut zum **Informatikunterricht**,
zum Beispiel für ein Namensschild für jeden Namen aus einer Liste.

> **In NIT-CAD:** 📖 Anleitung → PythonSCAD → **▶ Beispiel laden und berechnen**

![Reiter PythonSCAD mit dem Einkaufswagenchip](../../app/anleitung/img/python_modell.png?v=1.6.0)

## Wie das Beispiel gebaut ist

Erst addieren, dann abziehen. So denkt man in PythonSCAD:

```python
chip   = cylinder(r=durchmesser / 2, h=dicke)
griff  = cube([abstand - durchmesser / 2 + rand, steg, dicke]).translate([durchmesser / 2 - rand, -steg / 2, 0])
oese_k = cylinder(r=oese / 2, h=dicke).translate([abstand, 0, 0])
koerper = chip | griff | oese_k                       # vereinigen

mulde = cylinder(r=durchmesser / 2 - rand, h=1).translate([0, 0, dicke - vertiefung])
ringloch = cylinder(r=loch / 2, h=dicke + 2).translate([abstand, 0, -1])
show(koerper - mulde - ringloch - buchstaben)         # abziehen und anzeigen
```

Das ist dieselbe Reihenfolge wie im Lernbaustein mit Onshape: Kreis extrudieren, Mulde schneiden, Griff anbauen,
Loch, Initialen.

## Schritt für Schritt

### 1. Reiter wählen, KI vorbereiten, Bauteil beschreiben

Reiter **PythonSCAD** → **💬 An Chat → Start-Anweisung für PythonSCAD**, oder der Dialogpartner der Lehrkraft.
Dann:

> Konstruiere einen Einkaufswagenchip (Durchmesser 23,25 mm, Dicke 2,33 mm) mit 0,5 mm tiefer Mulde und 2,5 mm
> Rand. Seitlich ein 8 mm breiter Griff mit Öse (10 mm) und 5-mm-Loch, 20 mm von der Mitte. In die Mulde die
> Initialen „CAD“, 0,5 mm tief. Alle Maße als Variablen oben im Code.

### 2. Übernehmen, prüfen, ausführen

Nach **▶ In CAD übernehmen** erscheint die gelbe Leiste. PythonSCAD-Code ist echtes Python und könnte auch
Dateien löschen oder Programme starten. Deshalb rechnet NIT-CAD ihn erst nach deiner Freigabe.

![Gelbe Prüfleiste im Reiter PythonSCAD](../../app/anleitung/img/python_pruefen.png?v=1.6.0)

- Ein Bauteil braucht nur `from openscad import *`, eventuell noch `import math` oder `import random`.
- Tauchen `import os`, `subprocess`, `open(` oder `eval` auf, wird die Leiste rot. Dann lieber nachfragen.
- Nach der Freigabe darfst du die Regler frei benutzen. Die Freigabe gilt, bis neuer Code von außen kommt.

### 3. Mit Reglern spielen

Aus jeder Zeile wie `dicke = 2.33  # [1.5:0.01:4] Dicke in mm` wird im Reiter **Parameter** ein Regler. Die Angaben
in der Klammer sind kleinster Wert, Schrittweite und größter Wert, danach folgt die Beschreibung.

![Schieberegler aus den Parametern im Code](../../app/anleitung/img/python_regler.png?v=1.6.0)

Ausprobieren: Was passiert, wenn *rand* größer als der halbe Durchmesser wird? Warum?

### 4. Programmieren lernen

Gute Aufträge für den Chat:

> Mach aus den Initialen eine Liste von Namen und erzeuge für jeden Namen einen Chip. Leg alle Chips mit einer
> for-Schleife nebeneinander, mit 5 mm Abstand.

> Schreib eine Funktion chip(name, durchmesser), die einen fertigen Chip zurückgibt.

> Erkläre mir Zeile für Zeile, was dein Code macht.

### 5. Drucken und weitergeben

**🖨 An …** unten rechts in der 3D-Ansicht öffnet das Teil direkt im Slicer, **📁 Datei → STL / 3MF
exportieren** speichert es als Datei. Die Initialen sind 0,5 mm tief. Bei einer Düse von 0,4 mm sind das gut druckbare
2–3 Schichten.

PythonSCAD rechnet mit Dreiecksnetzen statt mit echten Flächen. Deshalb gibt es hier kein STEP und keine FEM. Dafür
sind die Reiter [FreeCAD](freecad.md) und [SolidCraft](solidcraft.md) da.

## Gut zu wissen

- `fn = 96` oben im Code macht Kreise rund. Höhere Werte machen die Rechnung langsam.
- Damit sich Körper sauber abziehen lassen, schneidet man etwas „zu viel“: Das Loch ist 2 mm höher als der Chip
  und beginnt bei −1 mm.
- Kanten abrunden ist in PythonSCAD umständlich. Für runde Kanten ist der Reiter [FreeCAD](freecad.md) besser.
- **OpenSCAD-Code aus dem Netz** (Dateien mit der Endung `.scad`): mit **📁 Datei → Öffnen** laden. NIT-CAD bietet
  dann an, ihn von der KI im Chat nach PythonSCAD übersetzen zu lassen.

<details>
<summary><b>Der komplette Beispiel-Code</b> (<a href="../../app/beispiele/chip_pythonscad.py">app/beispiele/chip_pythonscad.py</a>)</summary>

<!--BEISPIEL:chip_pythonscad.py-->
```python
# Einkaufswagenchip mit Öse für den Schlüsselring – PythonSCAD
# Idee: Lernbaustein „CAD 1 – Einfache Körper erstellen“ (F. Trittler, K. Meyer), cad1-os.nwt-online.de
# Maße wie eine 1-€-Münze, damit der Chip in den Einkaufswagen passt.
from openscad import *

durchmesser = 23.25  # [20:0.05:30] Durchmesser des Chips in mm (1-€-Münze: 23,25)
dicke = 2.33  # [1.5:0.01:4] Dicke in mm (1-€-Münze: 2,33)
rand = 2.5  # [1:0.5:5] Breite des Rands um die Vertiefung in mm
vertiefung = 0.5  # [0.2:0.1:1] Tiefe der Vertiefung in mm
abstand = 20  # [15:1:40] Abstand Chip-Mitte bis Öse-Mitte in mm
oese = 10  # [6:0.5:16] Außendurchmesser der Öse in mm
loch = 5  # [2:0.5:8] Loch für den Schlüsselring in mm
steg = 8  # [4:0.5:12] Breite des Griffs in mm
schrift = 5  # [3:0.5:8] Höhe der Buchstaben in mm
initialen = "CAD"

fn = 96

# 1. Chip, 2. Griff aus Rechteck und Kreis
chip = cylinder(r=durchmesser / 2, h=dicke)
griff = cube([abstand - durchmesser / 2 + rand, steg, dicke]).translate([durchmesser / 2 - rand, -steg / 2, 0])
oese_koerper = cylinder(r=oese / 2, h=dicke).translate([abstand, 0, 0])
koerper = chip | griff | oese_koerper

# 3. Vertiefung, 4. Loch, 5. Initialen
mulde = cylinder(r=durchmesser / 2 - rand, h=1).translate([0, 0, dicke - vertiefung])
ringloch = cylinder(r=loch / 2, h=dicke + 2).translate([abstand, 0, -1])
buchstaben = linear_extrude(text(initialen, size=schrift, halign="center", valign="center",
                                 font="Liberation Sans:style=Bold"), height=vertiefung + 0.01)
buchstaben = buchstaben.translate([0, 0, dicke - 2 * vertiefung])

show(koerper - mulde - ringloch - buchstaben)
```
<!--/BEISPIEL-->

</details>
