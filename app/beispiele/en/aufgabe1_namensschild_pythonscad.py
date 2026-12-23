# Project 1 (level 1): name plate – PythonSCAD
# A plate with two holes for screws; the name stands 1 mm proud on top of it.
from openscad import *

length = 80  # [50:1:150] Length of the plate in mm
width = 25  # [15:1:50] Width of the plate in mm
thickness = 3  # [2:0.5:6] Thickness of the plate in mm
hole = 4  # [2:0.5:6] Diameter of the holes in mm
margin = 6  # [4:0.5:12] Distance from hole centre to edge in mm
letters = 10  # [5:0.5:16] Height of the letters in mm
raised = 1  # [0.5:0.5:3] How far the lettering stands out (mm)
name = "Kim"

fn = 64

plate = cube([length, width, thickness])                                      # 1. plate
drill = cylinder(d=hole, h=thickness + 2)                                     # sticks out 1 mm at the bottom and top
left_hole = drill.translate([margin, width / 2, -1])                          # 2. hole on the left
right_hole = drill.translate([length - margin, width / 2, -1])                # 3. hole on the right

flat = text(name, size=letters, halign="center", valign="center", font="Liberation Sans:style=Bold")
lettering = linear_extrude(flat, height=raised)                               # 4. lettering on top
lettering = lettering.translate([length / 2, width / 2, thickness])

show((plate - left_hole - right_hole) | lettering)
