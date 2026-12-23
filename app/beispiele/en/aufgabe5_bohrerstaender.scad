// Project 5 (level 2): drill bit stand with labels – OpenSCAD
// A block with holes from 3 to 10 mm. A for loop makes all the holes and the numbers in front of them.

count = 8;        // [3:1:12] Number of holes
smallest = 3;     // [1:0.5:6] Smallest diameter in mm
step = 1;         // [0.5:0.5:2] How much bigger each next hole gets (mm)
spacing = 15;     // [10:1:25] Distance between hole centres in mm
width = 25;       // [18:1:40] Width of the block in mm
height = 20;      // [10:1:40] Height of the block in mm
depth = 15;       // [5:1:35] Depth of the holes in mm
clearance = 0.3;  // [0:0.05:0.6] Clearance so that the drill bit fits in (mm)

/* [Hidden] */
$fn = 48;
margin = 10;                                   // hole centre to end face
length = (count - 1) * spacing + 2 * margin;   // grows with the number of holes

difference() {
    cube([length, width, height]);
    for (i = [0 : count - 1]) {
        d = smallest + i * step;               // diameter of hole number i
        x = margin + i * spacing;
        translate([x, width / 2 + 3, height - depth])                  // hole
            cylinder(d = d + clearance, h = depth + 1);
        translate([x, 4, height - 0.6])                                // number in front of it, 0.6 mm deep
            linear_extrude(height = 1)
                text(str(d), size = 4, halign = "center", font = "Liberation Sans:style=Bold");
    }
}
