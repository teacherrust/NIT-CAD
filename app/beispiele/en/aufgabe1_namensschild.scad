// Project 1 (level 1): name plate – OpenSCAD
// A plate with two holes for screws; the name stands 1 mm proud on top of it.

length = 80;    // [50:1:150] Length of the plate in mm
width = 25;     // [15:1:50] Width of the plate in mm
thickness = 3;  // [2:0.5:6] Thickness of the plate in mm
hole = 4;       // [2:0.5:6] Diameter of the holes in mm
margin = 6;     // [4:0.5:12] Distance from hole centre to edge in mm
letters = 10;   // [5:0.5:16] Height of the letters in mm
raised = 1;     // [0.5:0.5:3] How far the lettering stands out (mm)
name = "Kim";

/* [Hidden] */
$fn = 64;

difference() {
    cube([length, width, thickness]);                                // 1. plate
    translate([margin, width / 2, -1])                               // 2. hole on the left
        cylinder(d = hole, h = thickness + 2);
    translate([length - margin, width / 2, -1])                      // 3. hole on the right
        cylinder(d = hole, h = thickness + 2);
}
translate([length / 2, width / 2, thickness])                        // 4. lettering on top
    linear_extrude(height = raised)
        text(name, size = letters, halign = "center", valign = "center",
             font = "Liberation Sans:style=Bold");
