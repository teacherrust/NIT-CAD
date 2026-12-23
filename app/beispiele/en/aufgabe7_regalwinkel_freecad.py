# Project 7 (level 3): shelf bracket for the FEM calculation – FreeCAD (Python script, Part workbench)
# An L-shaped bracket: one leg goes on the wall, one under the shelf. Rib and fillet make it stiffer.
import FreeCAD as App
import Part

leg = 80  # [40:1:150] Length of both legs in mm
width = 30  # [15:1:60] Width in mm
thickness = 5  # [2:0.5:12] Thickness of the material in mm
fillet = 4  # [0:0.5:10] Fillet in the inside corner in mm (0 = sharp corner)
rib = 1  # [0:1:1] Rib in the middle: 1 = yes, 0 = no
rib_thickness = 4  # [2:0.5:10] Thickness of the rib in mm
rib_length = 50  # [20:1:140] How far the rib reaches along the legs (mm)
hole = 5  # [3:0.5:8] Screw holes in mm

V = App.Vector

# 1. L profile: horizontal leg (under the shelf) and vertical leg (on the wall, at x = 0)
horizontal = Part.makeBox(leg, width, thickness)
vertical = Part.makeBox(thickness, width, leg)
result = horizontal.fuse(vertical).removeSplitter()

# 2. round the inside corner: this is where the stress is highest (notch effect)
if fillet > 0:
    inner = [e for e in result.Edges
             if abs(e.BoundBox.XMin - thickness) < 1e-6 and abs(e.BoundBox.XMax - thickness) < 1e-6
             and abs(e.BoundBox.ZMin - thickness) < 1e-6 and abs(e.BoundBox.ZMax - thickness) < 1e-6]
    result = result.makeFillet(fillet, inner)

# 3. rib: a triangle in the middle that connects both legs
if rib:
    y0 = (width - rib_thickness) / 2
    corners = [V(thickness, y0, thickness), V(rib_length, y0, thickness), V(thickness, y0, rib_length),
               V(thickness, y0, thickness)]
    triangle = Part.Face(Part.makePolygon(corners))
    result = result.fuse(triangle.extrude(V(0, rib_thickness, 0))).removeSplitter()

# 4. two screw holes in each leg, to the left and right of the rib
position = leg * 0.75
for y in (width / 4, width * 3 / 4):
    result = result.cut(Part.makeCylinder(hole / 2, thickness + 2, V(position, y, -1)))                 # shelf
    result = result.cut(Part.makeCylinder(hole / 2, thickness + 2, V(-1, y, position), V(1, 0, 0)))     # wall

Part.show(result, "ShelfBracket")
