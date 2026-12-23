# NIT-CAD – FEM zum Hören: Stimmgabel für den Kammerton a' (440 Hz)
# FEM → Berechnung „Eigenfrequenzen“: unten am Stiel einspannen, Werkstoff Baustahl.
# Gesucht ist die Schwingung, bei der die Zinken gegeneinander schwingen.
# Von Hand für eine Zinke:  f = 0,1615 · (h / l²) · √(E / ρ)
import FreeCAD as App
import Part

laenge = 84.4   # [40:0.1:150] Länge l der Zinken in mm
dicke = 4       # [2:0.5:8] Dicke h der Zinken in mm (in dieser Richtung schwingen sie)
breite = 5      # [3:0.5:12] Breite der Zinken in mm
abstand = 9     # [4:0.5:20] Lücke zwischen den Zinken in mm
bogen = 7       # [4:0.5:15] Höhe des Bogens unter den Zinken in mm
stiel = 35      # [15:1:60] Länge des Stiels in mm

V = App.Vector
aussen = abstand + 2 * dicke

unten = Part.makeBox(aussen, breite, bogen, V(-aussen / 2, -breite / 2, 0))
links = Part.makeBox(dicke, breite, laenge, V(-aussen / 2, -breite / 2, bogen))
rechts = Part.makeBox(dicke, breite, laenge, V(aussen / 2 - dicke, -breite / 2, bogen))
griff = Part.makeCylinder(breite / 2, stiel, V(0, 0, -stiel))

gabel = unten.fuse([links, rechts, griff]).removeSplitter()
Part.show(gabel, "Stimmgabel")
