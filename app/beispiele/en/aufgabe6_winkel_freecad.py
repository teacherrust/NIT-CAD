# Project 6 (level 2): bracket with chamfer and holes – FreeCAD (Python script, Part workbench)
# Base plate with an upright leg. Chamfer on the top edge, three holes from above, one cross hole.
import FreeCAD as App
import Part

length = 60  # [40:1:120] Length of the base plate in mm
width = 40  # [20:1:80] Width in mm
thickness = 8  # [4:1:15] Thickness of the base plate in mm
leg = 12  # [6:1:20] Thickness of the upright leg in mm
height = 30  # [20:1:80] Overall height in mm
chamfer = 3  # [0:0.5:6] Chamfer on the top edge in mm (0 = none)
hole = 8  # [4:0.5:14] Large hole in mm
screw = 5  # [3:0.5:8] Fixing holes in mm
margin = 8  # [5:0.5:15] Distance of the fixing holes from the edge in mm
cross = 6  # [3:0.5:10] Cross hole in the leg in mm

V = App.Vector

# 1. join base plate and leg into one body
plate = Part.makeBox(length, width, thickness)
upright = Part.makeBox(leg, width, height, V(length - leg, 0, 0))
result = plate.fuse(upright).removeSplitter()

# 2. chamfer on the inner top edge: find the edge that lies at the top (z = height) and inside (x = length - leg)
if chamfer > 0:
    xi = length - leg
    edges = [e for e in result.Edges
             if abs(e.BoundBox.ZMin - height) < 1e-6 and abs(e.BoundBox.ZMax - height) < 1e-6
             and abs(e.BoundBox.XMin - xi) < 1e-6 and abs(e.BoundBox.XMax - xi) < 1e-6]
    result = result.makeChamfer(chamfer, edges)

# 3. holes: a little longer than necessary, so that they go right through
bx = (length - leg) / 2                          # large hole in the middle of the free plate
holes = [
    Part.makeCylinder(hole / 2, thickness + 2, V(bx, width / 2, -1)),
    Part.makeCylinder(screw / 2, thickness + 2, V(margin, margin, -1)),
    Part.makeCylinder(screw / 2, thickness + 2, V(margin, width - margin, -1)),
    Part.makeCylinder(cross / 2, leg + 2, V(length - leg - 1, width / 2, (thickness + height) / 2), V(1, 0, 0)),
]
result = result.cut(holes)

Part.show(result, "Bracket")
