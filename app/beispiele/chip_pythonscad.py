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
