# Project 9 (level 3): coaster with a honeycomb pattern – PythonSCAD
# Two nested loops place hexagonal holes in rows, every second row shifted by half a cell.
# A condition only keeps the cells that fit completely into the circle.
import math

from openscad import *

diameter = 100  # [60:1:150] Diameter of the coaster in mm
thickness = 4  # [2:0.5:8] Thickness in mm
rim = 6  # [3:0.5:15] Solid material at the edge in mm
cell = 10  # [5:0.5:20] Size of a cell from side to side in mm
bridge = 2  # [1:0.5:5] Material between two cells in mm

fn = 96
r_corner = cell / math.sqrt(3)            # centre to corner of a hexagon with this width across flats
dx = cell + bridge                        # distance between cell centres in a row
dy = dx * math.sqrt(3) / 2                # distance between the rows
limit = diameter / 2 - rim - r_corner     # a cell centre may be at most this far from the middle


def cell_hole(x, y):
    """Hexagonal hole: a cylinder with 6 corners, turned by 30° (point facing up)."""
    return cylinder(r=r_corner, h=thickness + 2, fn=6).rotate([0, 0, 30]).translate([x, y, -1])


plate = cylinder(r=diameter / 2, h=thickness)
n = int(limit / dy) + 1
holes = None
count = 0
for row in range(-n, n + 1):
    y = row * dy
    shift = dx / 2 if row % 2 else 0      # every second row is shifted
    for column in range(-n - 1, n + 2):
        x = column * dx + shift
        if math.hypot(x, y) <= limit:     # only cells that fit in completely
            hole = cell_hole(x, y)
            holes = hole if holes is None else holes | hole
            count += 1

print(f"{count} cells")
show(plate - holes if holes is not None else plate)
