**Anleitung:** [Übersicht](README.md) · [Einrichtung](einrichtung.md) · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · OpenSCAD · [Onshape](onshape.md) · [FEM](fem.md) · [Aufgaben](aufgaben.md) ·
[Sicherheit](sicherheit.md) · [Lehrkräfte](lehrkraefte.md) · [English](en/openscad.md)

# Reiter OpenSCAD

*Beispiel: Einkaufswagenchip als Schlüsselanhänger*

[OpenSCAD](https://openscad.org) ist die einfachste CAD-Sprache. Es gibt Grundkörper (`cube`, `cylinder`,
`sphere`, `text`), man kann sie verschieben (`translate`), vereinigen (`union`) und abziehen (`difference`).
Das reicht für erstaunlich viele Teile. Der Code ist kurz, gut lesbar und perfekt für den **Einstieg** und den
**3D-Druck**.

> **In NIT-CAD:** 📖 Anleitung → OpenSCAD → **▶ Beispiel laden und berechnen**

![Reiter OpenSCAD mit dem Einkaufswagenchip](../../app/anleitung/img/scad_modell.png?v=1.4.0)

## Wie das Beispiel gebaut ist

Erst addieren, dann abziehen. So denkt man in OpenSCAD:

```openscad
difference() {
    union() {                                                      // 1. Chip + Griff + Öse
        cylinder(d = durchmesser, h = dicke);
        translate([durchmesser/2 - rand, -steg/2, 0])
            cube([abstand - durchmesser/2 + rand, steg, dicke]);
        translate([abstand, 0, 0]) cylinder(d = oese, h = dicke);
    }
    translate([0, 0, dicke - vertiefung])                          // 2. Mulde
        cylinder(d = durchmesser - 2*rand, h = 1);
    translate([abstand, 0, -1]) cylinder(d = loch, h = dicke + 2);  // 3. Loch
    translate([0, 0, dicke - 2*vertiefung])                        // 4. Initialen
        linear_extrude(vertiefung + 0.01)
            text(initialen, size = schrift, halign = "center", valign = "center");
}
```

Das ist dieselbe Reihenfolge wie im Lernbaustein mit Onshape: Kreis extrudieren, Mulde schneiden, Griff anbauen,
Loch, Initialen.

## Schritt für Schritt

### 1. Reiter wählen, KI vorbereiten, beschreiben

Reiter **OpenSCAD** → **💬 An Chat → Start-Anweisung für OpenSCAD**, oder der Dialogpartner deiner Lehrkraft.
Dann:

> Konstruiere einen Einkaufswagenchip (Durchmesser 23,25 mm, Dicke 2,33 mm) mit 0,5 mm tiefer Mulde und 2,5 mm
> Rand. Seitlich ein 8 mm breiter Griff mit Öse (10 mm) und 5-mm-Loch, 20 mm von der Mitte. In die Mulde die
> Initialen „CAD“, 0,5 mm tief. Alle Maße als Variablen mit Schiebereglern.

### 2. Übernehmen

**▶ In CAD übernehmen**, und schon ist der Chip da. OpenSCAD-Code kann keine Dateien löschen und keine
Programme starten. Deshalb rechnet NIT-CAD ihn sofort.

### 3. Mit Reglern spielen

Aus jeder Zeile wie `dicke = 2.33; // [1.5:0.01:4] Dicke in mm` wird ein Regler. Die Angaben in der Klammer sind
kleinster Wert, Schrittweite und größter Wert, danach folgt die Beschreibung. Das ist dieselbe Schreibweise wie
im OpenSCAD-„Customizer“ und auf Thingiverse.

![Schieberegler aus den OpenSCAD-Parametern](../../app/anleitung/img/scad_regler.png?v=1.4.0)

Ausprobieren: Was passiert, wenn *rand* größer als der halbe Durchmesser wird? Warum?

### 4. Drucken

**🖨 An …** unten rechts in der 3D-Ansicht öffnet das Teil direkt im Slicer. Als Datei geht es mit
**📁 Datei → STL exportieren** (oder 3MF). Die Initialen sind 0,5 mm tief. Bei einer
Düse von 0,4 mm sind das gut druckbare 2–3 Schichten.

## Gut zu wissen

- OpenSCAD-Code rechnet NIT-CAD mit PythonSCAD, wenn es installiert ist. Das ist viel schneller. Sonst rechnet
  OpenSCAD selbst.
- Kanten abrunden ist in OpenSCAD umständlich (`minkowski` ist sehr langsam). Für runde Kanten ist der Reiter
  [FreeCAD](freecad.md) besser.
- OpenSCAD liefert Dreiecksnetze, keine echten Flächen. Deshalb gibt es hier weder STEP noch FEM.
- `$fn = 96;` macht Kreise rund. Viel mehr verlangsamt die Rechnung.

<details>
<summary><b>Der komplette Beispiel-Code</b> (<a href="../../app/beispiele/chip_openscad.scad">app/beispiele/chip_openscad.scad</a>)</summary>

<!--BEISPIEL:chip_openscad.scad-->
```openscad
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
```
<!--/BEISPIEL-->

</details>
