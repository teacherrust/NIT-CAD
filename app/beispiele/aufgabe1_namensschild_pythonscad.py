# Aufgabe 1 (Stufe 1): Namensschild – PythonSCAD
# Eine Platte mit zwei Löchern zum Anschrauben, obendrauf steht der Name 1 mm vor.
from openscad import *

laenge = 80  # [50:1:150] Länge der Platte in mm
breite = 25  # [15:1:50] Breite der Platte in mm
dicke = 3  # [2:0.5:6] Dicke der Platte in mm
loch = 4  # [2:0.5:6] Durchmesser der Löcher in mm
rand = 6  # [4:0.5:12] Abstand Lochmitte bis Rand in mm
schrift = 10  # [5:0.5:16] Höhe der Buchstaben in mm
erhaben = 1  # [0.5:0.5:3] So weit steht die Schrift vor (mm)
name = "Kim"

fn = 64

platte = cube([laenge, breite, dicke])                                        # 1. Platte
bohrer = cylinder(d=loch, h=dicke + 2)                                        # ragt unten und oben 1 mm heraus
links = bohrer.translate([rand, breite / 2, -1])                              # 2. Loch links
rechts = bohrer.translate([laenge - rand, breite / 2, -1])                    # 3. Loch rechts

flach = text(name, size=schrift, halign="center", valign="center", font="Liberation Sans:style=Bold")
buchstaben = linear_extrude(flach, height=erhaben)                            # 4. Schrift obendrauf
buchstaben = buchstaben.translate([laenge / 2, breite / 2, dicke])

show((platte - links - rechts) | buchstaben)
