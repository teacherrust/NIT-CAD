# Aufgabe 8 (Stufe 3): Box mit Deckel – PythonSCAD
# Zwei Funktionen bauen Box und Deckel. Der Deckel stülpt sich über die Box: sein Innenmaß ist das Außenmaß der
# Box plus etwas Luft (Spiel). Beide Teile liegen nebeneinander, so wie sie gedruckt werden.
from openscad import *

innen_l = 60  # [20:1:150] Innenlänge der Box in mm
innen_b = 40  # [20:1:150] Innenbreite der Box in mm
innen_h = 25  # [10:1:100] Innenhöhe der Box in mm
wand = 2  # [1.2:0.2:5] Wandstärke in mm
spiel = 0.3  # [0:0.05:1] Luft zwischen Box und Deckel in mm (3D-Druck: 0,2 bis 0,4)
rand_h = 8  # [4:1:20] Höhe des Deckelrands in mm


def schale(l, b, h, w):
    """Offene Schale mit den Innenmaßen l × b × h und der Wandstärke w (Boden unten, oben offen)."""
    aussen = cube([l + 2 * w, b + 2 * w, h + w])
    innen = cube([l, b, h + 1]).translate([w, w, w])
    return aussen - innen


def box(l, b, h, w):
    return schale(l, b, h, w)


def deckel(l, b, w, s, h):
    """Deckel für eine Box mit den Innenmaßen l × b: innen so groß wie die Box außen, plus Spiel s."""
    return schale(l + 2 * w + 2 * s, b + 2 * w + 2 * s, h, w)


unten = box(innen_l, innen_b, innen_h, wand)
oben = deckel(innen_l, innen_b, wand, spiel, rand_h).translate([innen_l + 2 * wand + 10, 0, 0])

print(f"Box außen: {innen_l + 2 * wand:.1f} × {innen_b + 2 * wand:.1f} mm, "
      f"Deckel innen: {innen_l + 2 * wand + 2 * spiel:.1f} × {innen_b + 2 * wand + 2 * spiel:.1f} mm")
show(unten | oben)
