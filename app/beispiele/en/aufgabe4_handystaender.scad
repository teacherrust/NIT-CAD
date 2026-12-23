// Project 4 (level 2): phone stand – OpenSCAD
// Base plate, a lip at the front, a sloping backrest behind it. A slot in the middle lets the charging cable through.

width = 70;       // [50:1:120] Width of the stand in mm
depth = 80;       // [60:1:120] Depth of the base plate in mm
thickness = 5;    // [3:0.5:8] Thickness of the material in mm
lip = 15;         // [8:1:30] Height of the lip at the front in mm
gap = 22;         // [12:1:40] Distance from front edge to backrest in mm (room for the phone)
backrest = 90;    // [50:1:140] Length of the backrest in mm
angle = 65;       // [50:1:80] Slope of the backrest against the table in degrees
cable = 12;       // [0:1:20] Width of the cable slot in mm (0 = none)

difference() {
    union() {
        cube([depth, width, thickness]);                                 // 1. base plate
        cube([thickness, width, lip]);                                   // 2. lip at the front
        translate([gap, 0, thickness])                                   // 3. backrest: upright plate …
            rotate([0, 90 - angle, 0])                                   //    … tilted backwards
                cube([thickness, width, backrest]);
    }
    if (cable > 0)                                                       // 4. cable slot through base and lip
        translate([-1, (width - cable) / 2, -1])
            cube([gap + 1, cable, lip + 2]);
}
