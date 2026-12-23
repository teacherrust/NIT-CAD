# NIT-CAD – FEM mit Wärme: Kühlkörper für einen Chip
# FEM → Berechnung „Wärme“: Unterseite als warme Fläche mit Heizleistung (z. B. 5 W), Werkstoff Aluminium.
# Probiere aus: mehr Rippen, höhere Rippen, Lüfter statt ruhender Luft. Wie warm wird die Unterseite?
import FreeCAD as App
import Part

breite = 40     # [20:1:80] Breite in mm
tiefe = 40      # [20:1:80] Tiefe in mm
boden = 4       # [2:0.5:10] Dicke der Grundplatte in mm
rippen = 7      # [2:1:15] Anzahl der Rippen
hoehe = 20      # [5:1:50] Höhe der Rippen in mm
staerke = 1.5   # [1:0.5:4] Dicke einer Rippe in mm

V = App.Vector
koerper = Part.makeBox(breite, tiefe, boden)
schritt = (breite - staerke) / (rippen - 1)
teile = [Part.makeBox(staerke, tiefe, hoehe, V(i * schritt, 0, boden)) for i in range(int(rippen))]

kuehler = koerper.fuse(teile).removeSplitter()
Part.show(kuehler, "Kuehlkoerper")
