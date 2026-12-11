# Einkaufswagenchip mit Öse für den Schlüsselring – FreeCAD (Python-Skript, Arbeitsbereich Part)
# Idee: Lernbaustein „CAD 1 – Einfache Körper erstellen“ (F. Trittler, K. Meyer), cad1-os.nwt-online.de
# Maße wie eine 1-€-Münze, damit der Chip in den Einkaufswagen passt.
import FreeCAD as App
import Part

durchmesser = 23.25  # [20:0.05:30] Durchmesser des Chips in mm (1-€-Münze: 23,25)
dicke = 2.33  # [1.5:0.01:4] Dicke in mm (1-€-Münze: 2,33)
rand = 2.5  # [1:0.5:5] Breite des Rands um die Vertiefung in mm
vertiefung = 0.5  # [0.2:0.1:1] Tiefe der Vertiefung in mm
abstand = 20  # [15:1:40] Abstand Chip-Mitte bis Öse-Mitte in mm
oese = 10  # [6:0.5:16] Außendurchmesser der Öse in mm
loch = 5  # [2:0.5:8] Loch für den Schlüsselring in mm
steg = 8  # [4:0.5:12] Breite des Griffs in mm
rundung = 0.5  # [0:0.1:1] Radius der Kantenrundung in mm (0 = keine)
schrift = 5  # [3:0.5:8] Höhe der Buchstaben in mm
initialen = "CAD"

V = App.Vector

# 1. Chip, 2. Griff aus Rechteck und Kreis
chip = Part.makeCylinder(durchmesser / 2, dicke)
griff = Part.makeBox(abstand - durchmesser / 2 + rand, steg, dicke, V(durchmesser / 2 - rand, -steg / 2, 0))
oese_koerper = Part.makeCylinder(oese / 2, dicke, V(abstand, 0, 0))
teil = chip.fuse([griff, oese_koerper]).removeSplitter()

# Außenkanten runden (vor dem Ausschneiden, dann bleibt es einfach)
if rundung > 0:
    teil = teil.makeFillet(rundung, teil.Edges)

# 3. Vertiefung, 4. Loch für den Ring
mulde = Part.makeCylinder(durchmesser / 2 - rand, 1, V(0, 0, dicke - vertiefung))
ringloch = Part.makeCylinder(loch / 2, dicke + 2, V(abstand, 0, -1))
teil = teil.cut([mulde, ringloch])

# 5. Initialen: Schrift von FreeCAD (osifont), 0,5 mm tief in den Boden der Vertiefung
schriftart = App.getResourceDir() + "Mod/TechDraw/Resources/fonts/osifont-lgpl3fe.ttf"
zeichen = Part.makeWireString(initialen, schriftart, schrift, 0)
flaechen = [Part.Face(drahte, "Part::FaceMakerBullseye") for drahte in zeichen if drahte]
if flaechen:
    text = Part.makeCompound(flaechen)
    text.scale(schrift / text.BoundBox.YLength)       # genau „schrift“ mm hoch
    mitte = text.BoundBox.Center
    text.translate(V(-mitte.x, -mitte.y, dicke - 2 * vertiefung))
    teil = teil.cut(text.extrude(V(0, 0, vertiefung + 0.01)))

Part.show(teil, "Einkaufswagenchip")
