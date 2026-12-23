**Guide:** [Overview](README.md) · [Setup](einrichtung.md) · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [OpenSCAD](openscad.md) · Onshape · [FEM](fem.md) · [Projects](aufgaben.md) ·
[Security](sicherheit.md) · [Teachers](lehrkraefte.md) · [Deutsch](../onshape.md)

# Onshape tab

*Example: shopping trolley token as FeatureScript*

[Onshape](https://www.onshape.com) is a CAD program in the browser that many schools use. The AI writes
**FeatureScript** for it. This is the programming language that Onshape uses to build its own tools. NIT-CAD sends the
script to an Onshape document through the Onshape interface (API) and shows the result here in 3D.

> **Before you start:** A teacher has to enter an API key under **⚙ Options → Onshape** (see
> [Setup](einrichtung.md#onshape-api-key)). Every build uses about 5 API calls. Education accounts have 2,500 calls per year.
> That is why NIT-CAD **never builds automatically** in this tab, only when you click **▶ Build**.

| Code loaded, not sent yet | After ▶ Build, built by Onshape |
|---|---|
| ![Onshape tab before sending](../../../app/anleitung/en/img/onshape_reiter.png?v=1.4.0) | ![Built by Onshape](../../../app/anleitung/img/onshape_ergebnis.png?v=1.4.0) |

## Two ways to Onshape

| | Way A: FeatureScript in the Onshape tab | Way B: build in FreeCAD or SolidCraft, then send |
|---|---|---|
| How it works | AI writes FeatureScript → ▶ Build | Finish the part → **☁ Onshape → Send current model to Onshape** |
| Cost | ≈ 5 calls per build | ≈ 3–6 calls, only once at the end |
| Result in Onshape | a feature whose code you can keep changing in Onshape | imported part (STEP) with real faces |
| Recommendation | for courses that learn FeatureScript | **for everyone else**: trying things out costs nothing here |

## Step by step (way A)

### 1. Prepare the AI and describe the part

**Onshape** tab → **💬 To chat → Start prompt for Onshape**. Then:

> Design a shopping trolley token (diameter 23.25 mm, thickness 2.33 mm) with a recess 0.5 mm deep and a 2.5 mm rim.
> On the side there is a handle, 8 mm wide, with a loop (10 mm) and a 5 mm hole, 20 mm from the centre. Give all
> dimensions as constants at the top of the code.

Text is awkward in FeatureScript. It is better to add the initials in Onshape with the text tool of a sketch and then
cut them out 0.5 mm deep. The teaching unit does it the same way.

### 2. Check and send

After **▶ Send to CAD** the code is in the tab. The button shows **▶ Build ●**, which means: not sent yet. NIT-CAD
itself finds obvious mistakes, such as missing brackets or Python code that got in by accident. This needs no API
call. The code is only sent to Onshape when you click **▶ Build**.

### 3. Look at the result

NIT-CAD shows the part in 3D and reports errors from Onshape. With **☁ Onshape → Open Onshape document in the
browser** you can see the part in Onshape itself. It is in the document **“NIT-CAD”** of the account that the key
belongs to. NIT-CAD creates this document the first time.

## Good to know

- NIT-CAD automatically sets the first line `FeatureScript 2600;` to the current Onshape version.
- In FeatureScript, lengths always have a unit: `thickness * millimeter`.
- The key stays protected on the computer: encrypted on Windows, in the system’s keychain on macOS and Linux. For a
  class, it is best to use a separate school account.
- The status bar at the bottom right shows how many calls have been used.

<details>
<summary><b>The complete example code</b> (<a href="../../../app/beispiele/en/chip_onshape.fs">app/beispiele/en/chip_onshape.fs</a>)</summary>

<!--BEISPIEL:chip_onshape.fs-->
```
FeatureScript 2600;
import(path : "onshape/std/geometry.fs", version : "2600.0");

// Shopping trolley token with a loop for the key ring – Onshape (FeatureScript)
// Idea: German teaching unit “CAD 1 – Einfache Körper erstellen” (F. Trittler, K. Meyer), cad1-os.nwt-online.de
// In Onshape, the easiest way to add the initials is the text tool of a sketch.

const diameter = 23.25;    // [20:0.05:30] Diameter of the token in mm (€1 coin: 23.25)
const thickness = 2.33;    // [1.5:0.01:4] Thickness in mm (€1 coin: 2.33)
const rim = 2.5;           // [1:0.5:5] Width of the rim around the recess in mm
const recess = 0.5;        // [0.2:0.1:1] Depth of the recess in mm
const distance = 20;       // [15:1:40] Distance from token centre to loop centre in mm
const loop = 10;           // [6:0.5:16] Outer diameter of the loop in mm
const hole_diameter = 5;   // [2:0.5:8] Hole for the key ring in mm
const handle = 8;          // [4:0.5:12] Width of the handle in mm

annotation { "Feature Type Name" : "Trolley token" }
export const trolleyToken = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
    }
    {
        // 1. token, 2. handle made of a rectangle and a circle
        fCylinder(context, id + "token", {
                "bottomCenter" : vector(0, 0, 0) * millimeter,
                "topCenter" : vector(0, 0, thickness) * millimeter,
                "radius" : diameter / 2 * millimeter
        });
        fCuboid(context, id + "handle", {
                "corner1" : vector(diameter / 2 - rim, -handle / 2, 0) * millimeter,
                "corner2" : vector(distance, handle / 2, thickness) * millimeter
        });
        fCylinder(context, id + "loop", {
                "bottomCenter" : vector(distance, 0, 0) * millimeter,
                "topCenter" : vector(distance, 0, thickness) * millimeter,
                "radius" : loop / 2 * millimeter
        });
        const bodies = qUnion([qCreatedBy(id + "token", EntityType.BODY), qCreatedBy(id + "handle", EntityType.BODY),
                               qCreatedBy(id + "loop", EntityType.BODY)]);
        opBoolean(context, id + "join", {
                "tools" : bodies,
                "operationType" : BooleanOperationType.UNION
        });

        // 3. recess, 4. hole for the ring
        fCylinder(context, id + "recess", {
                "bottomCenter" : vector(0, 0, thickness - recess) * millimeter,
                "topCenter" : vector(0, 0, thickness + 1) * millimeter,
                "radius" : (diameter / 2 - rim) * millimeter
        });
        fCylinder(context, id + "hole", {
                "bottomCenter" : vector(distance, 0, -1) * millimeter,
                "topCenter" : vector(distance, 0, thickness + 1) * millimeter,
                "radius" : hole_diameter / 2 * millimeter
        });
        opBoolean(context, id + "cut", {
                "tools" : qUnion([qCreatedBy(id + "recess", EntityType.BODY), qCreatedBy(id + "hole", EntityType.BODY)]),
                "targets" : bodies,
                "operationType" : BooleanOperationType.SUBTRACTION
        });
    });
```
<!--/BEISPIEL-->

</details>
