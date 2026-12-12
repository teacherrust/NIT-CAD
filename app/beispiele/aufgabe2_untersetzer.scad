// Aufgabe 2 (Stufe 1): Untersetzer mit Rand – OpenSCAD
// Eine runde Scheibe, oben eine flache Mulde, damit kein Tropfen auf den Tisch läuft.

durchmesser = 90;   // [60:1:120] Durchmesser in mm
dicke = 5;          // [3:0.5:10] Dicke in mm
rand = 5;           // [2:0.5:15] Breite des Rands in mm
tiefe = 2;          // [0.5:0.5:4] Tiefe der Mulde in mm

/* [Hidden] */
$fn = 128;          // so viele Ecken hat der Kreis: mehr = runder

difference() {
    cylinder(d = durchmesser, h = dicke);                            // 1. Scheibe
    translate([0, 0, dicke - tiefe])                                 // 2. Mulde von oben
        cylinder(d = durchmesser - 2 * rand, h = tiefe + 1);
}
