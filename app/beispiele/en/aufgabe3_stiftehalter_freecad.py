# Project 3 (level 1): pen holder – FreeCAD (Python script, Part workbench)
# A block with six holes from above: three side by side, two rows.
import FreeCAD as App
import Part

length = 60  # [40:1:100] Length of the block in mm
width = 40  # [30:1:80] Width in mm
height = 50  # [30:1:100] Height in mm
hole = 10  # [6:0.5:16] Diameter of the holes in mm
depth = 40  # [10:1:90] Depth of the holes in mm
spacing = 18  # [12:1:30] Distance between the holes in mm

V = App.Vector

block = Part.makeBox(length, width, height)                     # 1. block

# 2. holes: cylinders that stick out at the top, so that they are cut away cleanly
mx, my = length / 2, width / 2                                  # centre of the top face
z = height - depth
holes = [
    Part.makeCylinder(hole / 2, depth + 1, V(mx - spacing, my - spacing / 2, z)),
    Part.makeCylinder(hole / 2, depth + 1, V(mx, my - spacing / 2, z)),
    Part.makeCylinder(hole / 2, depth + 1, V(mx + spacing, my - spacing / 2, z)),
    Part.makeCylinder(hole / 2, depth + 1, V(mx - spacing, my + spacing / 2, z)),
    Part.makeCylinder(hole / 2, depth + 1, V(mx, my + spacing / 2, z)),
    Part.makeCylinder(hole / 2, depth + 1, V(mx + spacing, my + spacing / 2, z)),
]
result = block.cut(holes)                                       # 3. subtract

Part.show(result, "PenHolder")
