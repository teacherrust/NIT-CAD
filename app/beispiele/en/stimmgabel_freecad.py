# NIT-CAD – FEM you can hear: a tuning fork for concert pitch A (440 Hz)
# FEM → calculate “Natural frequencies”: fix the bottom of the stem, material structural steel.
# Look for the vibration in which the prongs move against each other.
# By hand for one prong:  f = 0.1615 · (h / l²) · √(E / ρ)
import FreeCAD as App
import Part

length = 84.4   # [40:0.1:150] Length l of the prongs in mm
thickness = 4   # [2:0.5:8] Thickness h of the prongs in mm (they vibrate in this direction)
width = 5       # [3:0.5:12] Width of the prongs in mm
gap = 9         # [4:0.5:20] Gap between the prongs in mm
bridge = 7      # [4:0.5:15] Height of the bridge below the prongs in mm
stem = 35       # [15:1:60] Length of the stem in mm

V = App.Vector
outer = gap + 2 * thickness

bottom = Part.makeBox(outer, width, bridge, V(-outer / 2, -width / 2, 0))
left = Part.makeBox(thickness, width, length, V(-outer / 2, -width / 2, bridge))
right = Part.makeBox(thickness, width, length, V(outer / 2 - thickness, -width / 2, bridge))
handle = Part.makeCylinder(width / 2, stem, V(0, 0, -stem))

fork = bottom.fuse([left, right, handle]).removeSplitter()
Part.show(fork, "TuningFork")
