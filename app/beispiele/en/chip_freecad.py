# Shopping trolley token with a loop for the key ring – FreeCAD (Python script, Part workbench)
# Idea: German teaching unit “CAD 1 – Einfache Körper erstellen” (F. Trittler, K. Meyer), cad1-os.nwt-online.de
# Same size as a €1 coin, so that the token fits into the shopping trolley.
import FreeCAD as App
import Part

diameter = 23.25  # [20:0.05:30] Diameter of the token in mm (€1 coin: 23.25)
thickness = 2.33  # [1.5:0.01:4] Thickness in mm (€1 coin: 2.33)
rim = 2.5  # [1:0.5:5] Width of the rim around the recess in mm
recess = 0.5  # [0.2:0.1:1] Depth of the recess in mm
distance = 20  # [15:1:40] Distance from token centre to loop centre in mm
loop = 10  # [6:0.5:16] Outer diameter of the loop in mm
hole = 5  # [2:0.5:8] Hole for the key ring in mm
handle = 8  # [4:0.5:12] Width of the handle in mm
fillet = 0.5  # [0:0.1:1] Radius of the rounded edges in mm (0 = none)
letters = 5  # [3:0.5:8] Height of the letters in mm
initials = "CAD"

V = App.Vector

# 1. token, 2. handle made of a rectangle and a circle
token = Part.makeCylinder(diameter / 2, thickness)
handle_body = Part.makeBox(distance - diameter / 2 + rim, handle, thickness, V(diameter / 2 - rim, -handle / 2, 0))
loop_body = Part.makeCylinder(loop / 2, thickness, V(distance, 0, 0))
result = token.fuse([handle_body, loop_body]).removeSplitter()

# round the outer edges (before cutting anything out, that keeps it simple)
if fillet > 0:
    result = result.makeFillet(fillet, result.Edges)

# 3. recess, 4. hole for the ring
hollow = Part.makeCylinder(diameter / 2 - rim, 1, V(0, 0, thickness - recess))
ring_hole = Part.makeCylinder(hole / 2, thickness + 2, V(distance, 0, -1))
result = result.cut([hollow, ring_hole])

# 5. initials: FreeCAD's own font (osifont), 0.5 mm deep into the bottom of the recess
font = App.getResourceDir() + "Mod/TechDraw/Resources/fonts/osifont-lgpl3fe.ttf"
characters = Part.makeWireString(initials, font, letters, 0)
faces = [Part.Face(wires, "Part::FaceMakerBullseye") for wires in characters if wires]
if faces:
    text = Part.makeCompound(faces)
    text.scale(letters / text.BoundBox.YLength)       # exactly “letters” mm high
    centre = text.BoundBox.Center
    text.translate(V(-centre.x, -centre.y, thickness - 2 * recess))
    result = result.cut(text.extrude(V(0, 0, recess + 0.01)))

Part.show(result, "TrolleyToken")
