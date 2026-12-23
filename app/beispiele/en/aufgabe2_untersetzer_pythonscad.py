# Project 2 (level 1): coaster with a rim – PythonSCAD
# A round disc with a shallow hollow on top, so that no drop runs onto the table.
from openscad import *

diameter = 90  # [60:1:120] Diameter in mm
thickness = 5  # [3:0.5:10] Thickness in mm
rim = 5  # [2:0.5:15] Width of the rim in mm
depth = 2  # [0.5:0.5:4] Depth of the hollow in mm

fn = 128                                                       # number of corners of the circle: more = rounder

disc = cylinder(d=diameter, h=thickness)                       # 1. disc
hollow = cylinder(d=diameter - 2 * rim, h=depth + 1)           # 2. hollow: sticks out 1 mm at the top
hollow = hollow.translate([0, 0, thickness - depth])

show(disc - hollow)
