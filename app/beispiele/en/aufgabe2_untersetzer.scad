// Project 2 (level 1): coaster with a rim – OpenSCAD
// A round disc with a shallow hollow on top, so that no drop runs onto the table.

diameter = 90;      // [60:1:120] Diameter in mm
thickness = 5;      // [3:0.5:10] Thickness in mm
rim = 5;            // [2:0.5:15] Width of the rim in mm
depth = 2;          // [0.5:0.5:4] Depth of the hollow in mm

/* [Hidden] */
$fn = 128;          // number of corners of the circle: more = rounder

difference() {
    cylinder(d = diameter, h = thickness);                           // 1. disc
    translate([0, 0, thickness - depth])                             // 2. hollow from above
        cylinder(d = diameter - 2 * rim, h = depth + 1);
}
