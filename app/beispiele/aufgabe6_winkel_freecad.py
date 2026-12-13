# Aufgabe 6 (Stufe 2): Winkel mit Fase und Bohrungen – FreeCAD (Python-Skript, Arbeitsbereich Part)
# Grundplatte mit aufrechtem Schenkel. Fase an der oberen Kante, drei Bohrungen von oben, eine Querbohrung.
import FreeCAD as App
import Part

laenge = 60  # [40:1:120] Länge der Grundplatte in mm
breite = 40  # [20:1:80] Breite in mm
dicke = 8  # [4:1:15] Dicke der Grundplatte in mm
schenkel = 12  # [6:1:20] Dicke des aufrechten Schenkels in mm
hoehe = 30  # [20:1:80] Gesamthöhe in mm
fase = 3  # [0:0.5:6] Fase an der oberen Kante in mm (0 = keine)
bohrung = 8  # [4:0.5:14] Große Bohrung in mm
schraube = 5  # [3:0.5:8] Befestigungslöcher in mm
rand = 8  # [5:0.5:15] Abstand der Befestigungslöcher vom Rand in mm
quer = 6  # [3:0.5:10] Querbohrung im Schenkel in mm

V = App.Vector

# 1. Grundplatte und Schenkel zu einem Körper vereinigen
platte = Part.makeBox(laenge, breite, dicke)
aufrecht = Part.makeBox(schenkel, breite, hoehe, V(laenge - schenkel, 0, 0))
teil = platte.fuse(aufrecht).removeSplitter()

# 2. Fase an der oberen Innenkante: die Kante finden, die oben (z = hoehe) innen (x = laenge - schenkel) liegt
if fase > 0:
    xi = laenge - schenkel
    kanten = [k for k in teil.Edges
              if abs(k.BoundBox.ZMin - hoehe) < 1e-6 and abs(k.BoundBox.ZMax - hoehe) < 1e-6
              and abs(k.BoundBox.XMin - xi) < 1e-6 and abs(k.BoundBox.XMax - xi) < 1e-6]
    teil = teil.makeChamfer(fase, kanten)

# 3. Bohrungen: etwas länger als nötig, damit sie sauber durchgehen
bx = (laenge - schenkel) / 2                     # große Bohrung mitten in der freien Platte
bohrungen = [
    Part.makeCylinder(bohrung / 2, dicke + 2, V(bx, breite / 2, -1)),
    Part.makeCylinder(schraube / 2, dicke + 2, V(rand, rand, -1)),
    Part.makeCylinder(schraube / 2, dicke + 2, V(rand, breite - rand, -1)),
    Part.makeCylinder(quer / 2, schenkel + 2, V(laenge - schenkel - 1, breite / 2, (dicke + hoehe) / 2), V(1, 0, 0)),
]
teil = teil.cut(bohrungen)

Part.show(teil, "Winkel")
