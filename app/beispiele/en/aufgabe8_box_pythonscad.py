# Project 8 (level 3): box with lid – PythonSCAD
# Two functions build the box and the lid. The lid slips over the box: its inside size is the outside size of the
# box plus a little clearance. Both parts lie side by side, just as they are printed.
from openscad import *

inner_l = 60  # [20:1:150] Inside length of the box in mm
inner_w = 40  # [20:1:150] Inside width of the box in mm
inner_h = 25  # [10:1:100] Inside height of the box in mm
wall = 2  # [1.2:0.2:5] Wall thickness in mm
clearance = 0.3  # [0:0.05:1] Gap between box and lid in mm (3D printing: 0.2 to 0.4)
rim_h = 8  # [4:1:20] Height of the lid's rim in mm


def shell(l, w, h, t):
    """Open shell with the inside size l × w × h and the wall thickness t (floor at the bottom, open at the top)."""
    outside = cube([l + 2 * t, w + 2 * t, h + t])
    inside = cube([l, w, h + 1]).translate([t, t, t])
    return outside - inside


def box(l, w, h, t):
    return shell(l, w, h, t)


def lid(l, w, t, c, h):
    """Lid for a box with the inside size l × w: inside as big as the box outside, plus the clearance c."""
    return shell(l + 2 * t + 2 * c, w + 2 * t + 2 * c, h, t)


bottom = box(inner_l, inner_w, inner_h, wall)
top = lid(inner_l, inner_w, wall, clearance, rim_h).translate([inner_l + 2 * wall + 10, 0, 0])

print(f"Box outside: {inner_l + 2 * wall:.1f} × {inner_w + 2 * wall:.1f} mm, "
      f"lid inside: {inner_l + 2 * wall + 2 * clearance:.1f} × {inner_w + 2 * wall + 2 * clearance:.1f} mm")
show(bottom | top)
