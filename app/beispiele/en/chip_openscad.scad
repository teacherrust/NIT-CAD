// Shopping trolley token with a loop for the key ring – OpenSCAD
// Idea: German teaching unit “CAD 1 – Einfache Körper erstellen” (F. Trittler, K. Meyer), cad1-os.nwt-online.de
// Same size as a €1 coin, so that the token fits into the shopping trolley.

diameter = 23.25;    // [20:0.05:30] Diameter of the token in mm (€1 coin: 23.25)
thickness = 2.33;    // [1.5:0.01:4] Thickness in mm (€1 coin: 2.33)
rim = 2.5;           // [1:0.5:5] Width of the rim around the recess in mm
recess = 0.5;        // [0.2:0.1:1] Depth of the recess in mm
distance = 20;       // [15:1:40] Distance from token centre to loop centre in mm
loop = 10;           // [6:0.5:16] Outer diameter of the loop in mm
hole = 5;            // [2:0.5:8] Hole for the key ring in mm
handle = 8;          // [4:0.5:12] Width of the handle in mm
letters = 5;         // [3:0.5:8] Height of the letters in mm
initials = "CAD";

/* [Hidden] */
$fn = 96;

difference() {
    union() {
        cylinder(d = diameter, h = thickness);                      // 1. token
        translate([diameter / 2 - rim, -handle / 2, 0])             // 2. handle: rectangle …
            cube([distance - diameter / 2 + rim, handle, thickness]);
        translate([distance, 0, 0])                                 //    … and circle (loop)
            cylinder(d = loop, h = thickness);
    }
    translate([0, 0, thickness - recess])                           // 3. recess
        cylinder(d = diameter - 2 * rim, h = 1);
    translate([distance, 0, -1])                                    // 4. hole for the ring
        cylinder(d = hole, h = thickness + 2);
    translate([0, 0, thickness - 2 * recess])                       // 5. initials
        linear_extrude(height = recess + 0.01)
            text(initials, size = letters, halign = "center", valign = "center",
                 font = "Liberation Sans:style=Bold");
}
