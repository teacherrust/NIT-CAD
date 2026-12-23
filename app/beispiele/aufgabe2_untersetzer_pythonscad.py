# Aufgabe 2 (Stufe 1): Untersetzer mit Rand – PythonSCAD
# Eine runde Scheibe, oben eine flache Mulde, damit kein Tropfen auf den Tisch läuft.
from openscad import *

durchmesser = 90  # [60:1:120] Durchmesser in mm
dicke = 5  # [3:0.5:10] Dicke in mm
rand = 5  # [2:0.5:15] Breite des Rands in mm
tiefe = 2  # [0.5:0.5:4] Tiefe der Mulde in mm

fn = 128                                                       # so viele Ecken hat der Kreis: mehr = runder

scheibe = cylinder(d=durchmesser, h=dicke)                     # 1. Scheibe
mulde = cylinder(d=durchmesser - 2 * rand, h=tiefe + 1)        # 2. Mulde: ragt oben 1 mm heraus
mulde = mulde.translate([0, 0, dicke - tiefe])

show(scheibe - mulde)
