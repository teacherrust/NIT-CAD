# Aufgabe 7 (Stufe 3): Regalwinkel für die FEM-Rechnung – FreeCAD (Python-Skript, Arbeitsbereich Part)
# Ein L-Winkel: ein Schenkel an die Wand, einer unter das Brett. Rippe und Rundung machen ihn steifer.
import FreeCAD as App
import Part

schenkel = 80  # [40:1:150] Länge beider Schenkel in mm
breite = 30  # [15:1:60] Breite in mm
dicke = 5  # [2:0.5:12] Materialstärke in mm
rundung = 4  # [0:0.5:10] Rundung in der Innenecke in mm (0 = scharfe Ecke)
rippe = 1  # [0:1:1] Rippe in der Mitte: 1 = ja, 0 = nein
rippe_dicke = 4  # [2:0.5:10] Dicke der Rippe in mm
rippe_laenge = 50  # [20:1:140] Wie weit die Rippe an den Schenkeln entlang reicht (mm)
loch = 5  # [3:0.5:8] Schraubenlöcher in mm

V = App.Vector

# 1. L-Profil: waagerechter Schenkel (unter dem Brett) und senkrechter Schenkel (an der Wand, bei x = 0)
waagerecht = Part.makeBox(schenkel, breite, dicke)
senkrecht = Part.makeBox(dicke, breite, schenkel)
teil = waagerecht.fuse(senkrecht).removeSplitter()

# 2. Innenecke runden: Dort ist die Spannung am größten (Kerbwirkung)
if rundung > 0:
    innen = [k for k in teil.Edges
             if abs(k.BoundBox.XMin - dicke) < 1e-6 and abs(k.BoundBox.XMax - dicke) < 1e-6
             and abs(k.BoundBox.ZMin - dicke) < 1e-6 and abs(k.BoundBox.ZMax - dicke) < 1e-6]
    teil = teil.makeFillet(rundung, innen)

# 3. Rippe: ein Dreieck in der Mitte, das beide Schenkel verbindet
if rippe:
    y0 = (breite - rippe_dicke) / 2
    ecken = [V(dicke, y0, dicke), V(rippe_laenge, y0, dicke), V(dicke, y0, rippe_laenge), V(dicke, y0, dicke)]
    dreieck = Part.Face(Part.makePolygon(ecken))
    teil = teil.fuse(dreieck.extrude(V(0, rippe_dicke, 0))).removeSplitter()

# 4. Je zwei Schraubenlöcher, links und rechts neben der Rippe
lochstelle = schenkel * 0.75
for y in (breite / 4, breite * 3 / 4):
    teil = teil.cut(Part.makeCylinder(loch / 2, dicke + 2, V(lochstelle, y, -1)))                 # Brett
    teil = teil.cut(Part.makeCylinder(loch / 2, dicke + 2, V(-1, y, lochstelle), V(1, 0, 0)))     # Wand

Part.show(teil, "Regalwinkel")
