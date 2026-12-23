# Aufgabe 4 (Stufe 2): Handyständer – PythonSCAD
# Bodenplatte, vorn eine Lippe, dahinter eine schräge Lehne. Ein Schlitz in der Mitte lässt das Ladekabel durch.
from openscad import *

breite = 70  # [50:1:120] Breite des Ständers in mm
tiefe = 80  # [60:1:120] Tiefe der Bodenplatte in mm
dicke = 5  # [3:0.5:8] Materialstärke in mm
lippe = 15  # [8:1:30] Höhe der Lippe vorn in mm
abstand = 22  # [12:1:40] Abstand Vorderkante bis Lehne in mm (Platz für das Handy)
lehne = 90  # [50:1:140] Länge der Lehne in mm
winkel = 65  # [50:1:80] Neigung der Lehne gegen den Tisch in Grad
kabel = 12  # [0:1:20] Breite des Kabelschlitzes in mm (0 = keiner)

boden = cube([tiefe, breite, dicke])                           # 1. Bodenplatte
vorn = cube([dicke, breite, lippe])                            # 2. Lippe vorn
hinten = cube([dicke, breite, lehne])                          # 3. Lehne: aufrechte Platte …
hinten = hinten.rotate([0, 90 - winkel, 0])                    #    … nach hinten gekippt …
hinten = hinten.translate([abstand, 0, dicke])                 #    … und an ihren Platz geschoben
staender = boden | vorn | hinten

if kabel > 0:                                                  # 4. Kabelschlitz durch Boden und Lippe
    schlitz = cube([abstand + 1, kabel, lippe + 2])
    staender = staender - schlitz.translate([-1, (breite - kabel) / 2, -1])

show(staender)
