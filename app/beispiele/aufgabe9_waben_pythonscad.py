# Aufgabe 9 (Stufe 3): Untersetzer mit Wabenmuster – PythonSCAD
# Zwei verschachtelte Schleifen setzen sechseckige Löcher in Reihen, jede zweite Reihe um eine halbe Wabe versetzt.
# Eine Bedingung lässt nur die Waben stehen, die ganz in den Kreis passen.
import math

from openscad import *

durchmesser = 100  # [60:1:150] Durchmesser des Untersetzers in mm
dicke = 4  # [2:0.5:8] Dicke in mm
rand = 6  # [3:0.5:15] Volles Material am Rand in mm
wabe = 10  # [5:0.5:20] Größe einer Wabe von Seite zu Seite in mm
steg = 2  # [1:0.5:5] Steg zwischen zwei Waben in mm

fn = 96
r_ecke = wabe / math.sqrt(3)              # Mitte bis Ecke eines Sechsecks mit dieser Schlüsselweite
dx = wabe + steg                          # Abstand der Wabenmitten in einer Reihe
dy = dx * math.sqrt(3) / 2                # Abstand der Reihen
grenze = durchmesser / 2 - rand - r_ecke  # so weit darf eine Wabenmitte höchstens von der Mitte weg sein


def wabe_loch(x, y):
    """Sechseckiges Loch: ein Zylinder mit 6 Ecken, um 30° gedreht (Spitze nach oben)."""
    return cylinder(r=r_ecke, h=dicke + 2, fn=6).rotate([0, 0, 30]).translate([x, y, -1])


teller = cylinder(r=durchmesser / 2, h=dicke)
n = int(grenze / dy) + 1
loecher = None
anzahl = 0
for reihe in range(-n, n + 1):
    y = reihe * dy
    versatz = dx / 2 if reihe % 2 else 0  # jede zweite Reihe versetzt
    for spalte in range(-n - 1, n + 2):
        x = spalte * dx + versatz
        if math.hypot(x, y) <= grenze:    # nur Waben, die ganz hineinpassen
            loch = wabe_loch(x, y)
            loecher = loch if loecher is None else loecher | loch
            anzahl += 1

print(f"{anzahl} Waben")
show(teller - loecher if loecher is not None else teller)
