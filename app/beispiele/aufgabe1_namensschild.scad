// Aufgabe 1 (Stufe 1): Namensschild – OpenSCAD
// Eine Platte mit zwei Löchern zum Anschrauben, obendrauf steht der Name 1 mm vor.

laenge = 80;    // [50:1:150] Länge der Platte in mm
breite = 25;    // [15:1:50] Breite der Platte in mm
dicke = 3;      // [2:0.5:6] Dicke der Platte in mm
loch = 4;       // [2:0.5:6] Durchmesser der Löcher in mm
rand = 6;       // [4:0.5:12] Abstand Lochmitte bis Rand in mm
schrift = 10;   // [5:0.5:16] Höhe der Buchstaben in mm
erhaben = 1;    // [0.5:0.5:3] So weit steht die Schrift vor (mm)
name = "Kim";

/* [Hidden] */
$fn = 64;

difference() {
    cube([laenge, breite, dicke]);                                   // 1. Platte
    translate([rand, breite / 2, -1])                                // 2. Loch links
        cylinder(d = loch, h = dicke + 2);
    translate([laenge - rand, breite / 2, -1])                       // 3. Loch rechts
        cylinder(d = loch, h = dicke + 2);
}
translate([laenge / 2, breite / 2, dicke])                           // 4. Schrift obendrauf
    linear_extrude(height = erhaben)
        text(name, size = schrift, halign = "center", valign = "center",
             font = "Liberation Sans:style=Bold");
