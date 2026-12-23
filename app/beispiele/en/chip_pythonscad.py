# Shopping trolley token with a loop for the key ring – PythonSCAD
# Idea: German teaching unit “CAD 1 – Einfache Körper erstellen” (F. Trittler, K. Meyer), cad1-os.nwt-online.de
# Same size as a €1 coin, so that the token fits into the shopping trolley.
from openscad import *

diameter = 23.25  # [20:0.05:30] Diameter of the token in mm (€1 coin: 23.25)
thickness = 2.33  # [1.5:0.01:4] Thickness in mm (€1 coin: 2.33)
rim = 2.5  # [1:0.5:5] Width of the rim around the recess in mm
recess = 0.5  # [0.2:0.1:1] Depth of the recess in mm
distance = 20  # [15:1:40] Distance from token centre to loop centre in mm
loop = 10  # [6:0.5:16] Outer diameter of the loop in mm
hole = 5  # [2:0.5:8] Hole for the key ring in mm
handle = 8  # [4:0.5:12] Width of the handle in mm
letters = 5  # [3:0.5:8] Height of the letters in mm
initials = "CAD"

fn = 96

# 1. token, 2. handle made of a rectangle and a circle
token = cylinder(r=diameter / 2, h=thickness)
handle_body = cube([distance - diameter / 2 + rim, handle, thickness]).translate([diameter / 2 - rim, -handle / 2, 0])
loop_body = cylinder(r=loop / 2, h=thickness).translate([distance, 0, 0])
body = token | handle_body | loop_body

# 3. recess, 4. hole, 5. initials
hollow = cylinder(r=diameter / 2 - rim, h=1).translate([0, 0, thickness - recess])
ring_hole = cylinder(r=hole / 2, h=thickness + 2).translate([distance, 0, -1])
lettering = linear_extrude(text(initials, size=letters, halign="center", valign="center",
                                font="Liberation Sans:style=Bold"), height=recess + 0.01)
lettering = lettering.translate([0, 0, thickness - 2 * recess])

show(body - hollow - ring_hole - lettering)
