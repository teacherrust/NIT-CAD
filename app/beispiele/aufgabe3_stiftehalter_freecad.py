# Aufgabe 3 (Stufe 1): Stiftehalter – FreeCAD (Python-Skript, Arbeitsbereich Part)
# Ein Klotz mit sechs Bohrungen von oben: drei nebeneinander, zwei Reihen.
import FreeCAD as App
import Part

laenge = 60  # [40:1:100] Länge des Klotzes in mm
breite = 40  # [30:1:80] Breite in mm
hoehe = 50  # [30:1:100] Höhe in mm
loch = 10  # [6:0.5:16] Durchmesser der Bohrungen in mm
tiefe = 40  # [10:1:90] Tiefe der Bohrungen in mm
abstand = 18  # [12:1:30] Abstand der Bohrungen in mm

V = App.Vector

klotz = Part.makeBox(laenge, breite, hoehe)                     # 1. Klotz

# 2. Bohrungen: Zylinder, die oben herausragen, damit sauber abgezogen wird
mx, my = laenge / 2, breite / 2                                 # Mitte der Oberseite
z = hoehe - tiefe
bohrungen = [
    Part.makeCylinder(loch / 2, tiefe + 1, V(mx - abstand, my - abstand / 2, z)),
    Part.makeCylinder(loch / 2, tiefe + 1, V(mx, my - abstand / 2, z)),
    Part.makeCylinder(loch / 2, tiefe + 1, V(mx + abstand, my - abstand / 2, z)),
    Part.makeCylinder(loch / 2, tiefe + 1, V(mx - abstand, my + abstand / 2, z)),
    Part.makeCylinder(loch / 2, tiefe + 1, V(mx, my + abstand / 2, z)),
    Part.makeCylinder(loch / 2, tiefe + 1, V(mx + abstand, my + abstand / 2, z)),
]
teil = klotz.cut(bohrungen)                                     # 3. abziehen

Part.show(teil, "Stiftehalter")
