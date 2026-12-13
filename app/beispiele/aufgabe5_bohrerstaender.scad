// Aufgabe 5 (Stufe 2): Bohrerständer mit Beschriftung – OpenSCAD
// Ein Block mit Bohrungen von 3 bis 10 mm. Eine for-Schleife macht alle Löcher und die Zahlen davor.

anzahl = 8;       // [3:1:12] Anzahl der Bohrungen
kleinster = 3;    // [1:0.5:6] Kleinster Durchmesser in mm
schritt = 1;      // [0.5:0.5:2] So viel größer wird jedes nächste Loch (mm)
abstand = 15;     // [10:1:25] Abstand der Lochmitten in mm
breite = 25;      // [18:1:40] Breite des Blocks in mm
hoehe = 20;       // [10:1:40] Höhe des Blocks in mm
tiefe = 15;       // [5:1:35] Tiefe der Bohrungen in mm
spiel = 0.3;      // [0:0.05:0.6] Luft, damit der Bohrer hineinpasst (mm)

/* [Hidden] */
$fn = 48;
rand = 10;                                     // Lochmitte bis Stirnseite
laenge = (anzahl - 1) * abstand + 2 * rand;    // wächst mit der Anzahl

difference() {
    cube([laenge, breite, hoehe]);
    for (i = [0 : anzahl - 1]) {
        d = kleinster + i * schritt;           // Durchmesser des i-ten Lochs
        x = rand + i * abstand;
        translate([x, breite / 2 + 3, hoehe - tiefe])                  // Bohrung
            cylinder(d = d + spiel, h = tiefe + 1);
        translate([x, 4, hoehe - 0.6])                                 // Zahl davor, 0,6 mm tief
            linear_extrude(height = 1)
                text(str(d), size = 4, halign = "center", font = "Liberation Sans:style=Bold");
    }
}
