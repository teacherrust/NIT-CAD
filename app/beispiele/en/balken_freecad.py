# NIT-CAD – FEM you can check by hand: a cantilever beam, fixed at one end
# Fix it on the left (x = 0), apply the force downwards (−Z) on the right (x = length).
# By hand:  σ = F·l / W  with W = b·h²/6     and     f = F·l³ / (3·E·I)  with I = b·h³/12
import FreeCAD as App
import Part

length = 100   # [40:5:200] Length l in mm
width = 10     # [4:1:30] Width b in mm
height = 10    # [4:1:30] Height h in mm

beam = Part.makeBox(length, width, height)
Part.show(beam, "Beam")
