// Einkaufswagenchip mit Öse für den Schlüsselring – OpenSCAD
// Idee: Lernbaustein „CAD 1 – Einfache Körper erstellen“ (F. Trittler, K. Meyer), cad1-os.nwt-online.de
// Maße wie eine 1-€-Münze, damit der Chip in den Einkaufswagen passt.

durchmesser = 23.25; // [20:0.05:30] Durchmesser des Chips in mm (1-€-Münze: 23,25)
dicke = 2.33;        // [1.5:0.01:4] Dicke in mm (1-€-Münze: 2,33)
rand = 2.5;          // [1:0.5:5] Breite des Rands um die Vertiefung in mm
vertiefung = 0.5;    // [0.2:0.1:1] Tiefe der Vertiefung in mm
abstand = 20;        // [15:1:40] Abstand Chip-Mitte bis Öse-Mitte in mm
oese = 10;           // [6:0.5:16] Außendurchmesser der Öse in mm
loch = 5;            // [2:0.5:8] Loch für den Schlüsselring in mm
steg = 8;            // [4:0.5:12] Breite des Griffs in mm
schrift = 5;         // [3:0.5:8] Höhe der Buchstaben in mm
initialen = "CAD";

/* [Hidden] */
$fn = 96;

difference() {
    union() {
        cylinder(d = durchmesser, h = dicke);                       // 1. Chip
        translate([durchmesser / 2 - rand, -steg / 2, 0])           // 2. Griff: Rechteck …
            cube([abstand - durchmesser / 2 + rand, steg, dicke]);
        translate([abstand, 0, 0])                                  //    … und Kreis (Öse)
            cylinder(d = oese, h = dicke);
    }
    translate([0, 0, dicke - vertiefung])                           // 3. Vertiefung
        cylinder(d = durchmesser - 2 * rand, h = 1);
    translate([abstand, 0, -1])                                     // 4. Loch für den Ring
        cylinder(d = loch, h = dicke + 2);
    translate([0, 0, dicke - 2 * vertiefung])                       // 5. Initialen
        linear_extrude(height = vertiefung + 0.01)
            text(initialen, size = schrift, halign = "center", valign = "center",
                 font = "Liberation Sans:style=Bold");
}
