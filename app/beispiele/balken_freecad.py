# NIT-CAD – FEM zum Nachrechnen: einseitig eingespannter Biegebalken
# Links (x = 0) einspannen, rechts (x = laenge) die Kraft nach unten (−Z) anbringen.
# Von Hand:  σ = F·l / W  mit W = b·h²/6     und     f = F·l³ / (3·E·I)  mit I = b·h³/12
import FreeCAD as App
import Part

laenge = 100   # [40:5:200] Länge l in mm
breite = 10    # [4:1:30] Breite b in mm
hoehe = 10     # [4:1:30] Höhe h in mm

balken = Part.makeBox(laenge, breite, hoehe)
Part.show(balken, "Biegebalken")
