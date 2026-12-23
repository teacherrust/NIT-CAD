**Guide:** [Overview](README.md) · [Setup](einrichtung.md) · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · OpenSCAD · [Onshape](onshape.md) · [FEM](fem.md) · [Projects](aufgaben.md) ·
[Security](sicherheit.md) · [Teachers](lehrkraefte.md) · [Deutsch](../openscad.md)

# OpenSCAD tab

*Example: shopping trolley token as a key ring*

[OpenSCAD](https://openscad.org) is the simplest CAD language. There are basic shapes (`cube`, `cylinder`,
`sphere`, `text`), and you can move them (`translate`), join them (`union`) and subtract them (`difference`).
That is enough for a surprising number of parts. The code is short, easy to read and perfect for **getting started**
and for **3D printing**.

> **In NIT-CAD:** 📖 Guide → OpenSCAD → **▶ Load and build the example**

![OpenSCAD tab with the trolley token](../../../app/anleitung/en/img/scad_modell.png?v=1.4.0)

## How the example is built

First add, then subtract. That is how you think in OpenSCAD:

```openscad
difference() {
    union() {                                                      // 1. token + handle + loop
        cylinder(d = diameter, h = thickness);
        translate([diameter/2 - rim, -handle/2, 0])
            cube([distance - diameter/2 + rim, handle, thickness]);
        translate([distance, 0, 0]) cylinder(d = loop, h = thickness);
    }
    translate([0, 0, thickness - recess])                          // 2. recess
        cylinder(d = diameter - 2*rim, h = 1);
    translate([distance, 0, -1]) cylinder(d = hole, h = thickness + 2);  // 3. hole
    translate([0, 0, thickness - 2*recess])                        // 4. initials
        linear_extrude(recess + 0.01)
            text(initials, size = letters, halign = "center", valign = "center");
}
```

This is the same order as in the teaching unit with Onshape: extrude a circle, cut the recess, add the handle, hole,
initials.

## Step by step

### 1. Choose the tab, prepare the AI, describe the part

**OpenSCAD** tab → **💬 To chat → Start prompt for OpenSCAD**, or your teacher’s dialogue partner.
Then:

> Design a shopping trolley token (diameter 23.25 mm, thickness 2.33 mm) with a recess 0.5 mm deep and a 2.5 mm rim.
> On the side there is a handle, 8 mm wide, with a loop (10 mm) and a 5 mm hole, 20 mm from the centre. Put the
> initials “CAD” into the recess, 0.5 mm deep. Give all dimensions as variables with sliders.

### 2. Send it to CAD

Click **▶ Send to CAD**, and there is your token. OpenSCAD code cannot delete files or start programs. That is why
NIT-CAD builds it straight away.

### 3. Play with the sliders

Every line like `thickness = 2.33; // [1.5:0.01:4] Thickness in mm` becomes a slider. The numbers in the brackets are
the smallest value, the step and the largest value. After that comes the description. This is the same notation as in
the OpenSCAD “Customizer” and on Thingiverse.

![Sliders made from the OpenSCAD parameters](../../../app/anleitung/en/img/scad_regler.png?v=1.4.0)

Try it out: What happens if *rim* becomes larger than half the diameter? Why?

### 4. Print it

**🖨 To …** at the bottom right in the 3D view opens the part directly in the slicer. To save it as a file, use
**📁 File → Export STL** (or 3MF). The initials are 0.5 mm deep. With a 0.4 mm nozzle, that is 2–3 layers, which
print well.

## Good to know

- NIT-CAD builds OpenSCAD code with PythonSCAD if it is installed. That is much faster. Otherwise OpenSCAD itself
  does the work.
- Rounding edges is awkward in OpenSCAD (`minkowski` is very slow). For rounded edges, the [FreeCAD](freecad.md) tab
  is better.
- OpenSCAD produces triangle meshes, not real faces. That is why there is neither STEP nor FEM here.
- `$fn = 96;` makes circles round. A much higher value slows down the build.

<details>
<summary><b>The complete example code</b> (<a href="../../../app/beispiele/en/chip_openscad.scad">app/beispiele/en/chip_openscad.scad</a>)</summary>

<!--BEISPIEL:chip_openscad.scad-->
```openscad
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
```
<!--/BEISPIEL-->

</details>
