# NIT-CAD – FEM with heat: a heat sink for a chip
# FEM → calculate “Heat”: bottom as the warm face with a heating power (e.g. 5 W), material aluminium.
# Try it out: more fins, taller fins, a fan instead of still air. How warm does the bottom get?
import FreeCAD as App
import Part

width = 40      # [20:1:80] Width in mm
depth = 40      # [20:1:80] Depth in mm
base = 4        # [2:0.5:10] Thickness of the base plate in mm
fins = 7        # [2:1:15] Number of fins
height = 20     # [5:1:50] Height of the fins in mm
thickness = 1.5 # [1:0.5:4] Thickness of one fin in mm

V = App.Vector
plate = Part.makeBox(width, depth, base)
step = (width - thickness) / (fins - 1)
parts = [Part.makeBox(thickness, depth, height, V(i * step, 0, base)) for i in range(int(fins))]

sink = plate.fuse(parts).removeSplitter()
Part.show(sink, "HeatSink")
