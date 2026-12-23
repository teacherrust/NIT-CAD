**Guide:** [Overview](README.md) · [Setup](einrichtung.md) · FreeCAD · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [OpenSCAD](openscad.md) · [Onshape](onshape.md) · [FEM](fem.md) · [Projects](aufgaben.md) ·
[Security](sicherheit.md) · [Teachers](lehrkraefte.md) · [Deutsch](../freecad.md)

# FreeCAD tab

*Example: shopping trolley token as a key ring*

The AI writes a short Python script for [FreeCAD](https://www.freecad.org). NIT-CAD lets FreeCAD do the
calculations in the background. The result is a real CAD model with faces and edges. That is why rounded edges,
export as **STEP** (for Onshape and other CAD programs) and [FEM](fem.md) all work here.

> **In NIT-CAD:** 📖 Guide → FreeCAD → **▶ Load and build the example**

![FreeCAD tab with the trolley token](../../../app/anleitung/en/img/freecad_modell.png?v=1.4.0)

## Step by step

### 1. Choose the tab and prepare the AI

Click the **FreeCAD** tab at the top. Use your teacher’s dialogue partner. Or click **💬 To chat →
Start prompt for FreeCAD** and send the prompt in the chat. Then the AI knows what to do: write a FreeCAD script,
give all dimensions as parameters and call `Part.show(...)` at the end.

### 2. Describe the part

> Design a shopping trolley token as a key ring. The token is the same size as a €1 coin: diameter 23.25 mm,
> thickness 2.33 mm. On top there is a recess, 0.5 mm deep, with a 2.5 mm rim. On the side there is a handle, 8 mm
> wide, with a round loop (diameter 10 mm) and a 5 mm hole for the key ring. The centre of the hole is 20 mm from the
> centre of the token. Put the initials “CAD” into the recess, 0.5 mm deep. Round all edges by 0.5 mm. Please give
> all dimensions as parameters.

Why 23.25 mm? The token replaces a €1 coin in the shopping trolley, so it has to be exactly the same size.

### 3. Send the code to CAD – and check it

In the chat, click **▶ Send to CAD** below the code. The code is now on the left in the **Code** tab. A FreeCAD
script is real Python, so NIT-CAD does not build it straight away. First you see the **yellow bar**:

![Yellow bar: check the code first, then run it](../../../app/anleitung/en/img/freecad_pruefen.png?v=1.4.0)

- Take a quick look at the code. Are there only `import FreeCAD` and `import Part` at the top, followed by numbers
  and solids? Then click **▶ Run**.
- If the bar turns **red**, NIT-CAD has found suspicious commands, for example `os.remove` or `subprocess`. A part
  never needs these. Ask in the chat what they are for.

### 4. Look at the model and change dimensions

Turn the token with the mouse. At the bottom left you can see width × depth × height. The **Parameters** tab has a
slider for every number that has a comment like `# [20:0.05:30]` in the code. The three numbers mean: smallest value,
step, largest value. When you move a slider, NIT-CAD rebuilds the model straight away, and the line in the code
changes too.

![Parameters tab with sliders](../../../app/anleitung/en/img/freecad_regler.png?v=1.4.0)

### 5. Develop it further

Ask for changes in the chat, for example:

> Put a heart into the recess instead of the initials.

> The handle should get narrower towards the loop.

Have you moved any sliders? Then send the AI your code first: **💬 To chat → Send current code**. Otherwise it
carries on with the old dimensions. If you get an error message, click **Send error to chat**.

### 6. Print, share, check

- **🖨 To …** (bottom right in the 3D view): opens the part directly in the slicer for the 3D printer.
  **📁 File → Export STL** saves it as a file.
- **📁 File → ✂ For the laser cutter**: outline as SVG or DXF for flat parts, see
  [3D printers and laser cutters](README.md#3d-printers-and-laser-cutters).
- **📁 File → Export STEP**: for Onshape, Fusion, SolidWorks … To send it directly to Onshape, use
  **☁ Onshape → Send current model to Onshape**.
- **🧩 Open in FreeCAD**: opens the part in the FreeCAD program so that you can continue working on it with the mouse.
- **FEM** (at the bottom): Will the loop hold when someone pulls on the bunch of keys? → [FEM](fem.md)

## Good to know

- The AI should use the **Part** workbench: `Part.makeBox`, `makeCylinder`, `fuse`, `cut`, `makeFillet`. With
  sketches that have constraints (Sketcher), the AI makes more mistakes.
- It is best to round the edges last: `result.makeFillet(0.5, result.Edges)`. If the radius is too large for an
  edge, FreeCAD reports an error. Then make the radius smaller.
- For text there is `Part.makeWireString` with a font file. The example uses the font that comes with FreeCAD.
- FreeCAD runs without its window here, so commands with `FreeCADGui` do not work.

<details>
<summary><b>The complete example code</b> (<a href="../../../app/beispiele/en/chip_freecad.py">app/beispiele/en/chip_freecad.py</a>)</summary>

<!--BEISPIEL:chip_freecad.py-->
```python
# Shopping trolley token with a loop for the key ring – FreeCAD (Python script, Part workbench)
# Idea: German teaching unit “CAD 1 – Einfache Körper erstellen” (F. Trittler, K. Meyer), cad1-os.nwt-online.de
# Same size as a €1 coin, so that the token fits into the shopping trolley.
import FreeCAD as App
import Part

diameter = 23.25  # [20:0.05:30] Diameter of the token in mm (€1 coin: 23.25)
thickness = 2.33  # [1.5:0.01:4] Thickness in mm (€1 coin: 2.33)
rim = 2.5  # [1:0.5:5] Width of the rim around the recess in mm
recess = 0.5  # [0.2:0.1:1] Depth of the recess in mm
distance = 20  # [15:1:40] Distance from token centre to loop centre in mm
loop = 10  # [6:0.5:16] Outer diameter of the loop in mm
hole = 5  # [2:0.5:8] Hole for the key ring in mm
handle = 8  # [4:0.5:12] Width of the handle in mm
fillet = 0.5  # [0:0.1:1] Radius of the rounded edges in mm (0 = none)
letters = 5  # [3:0.5:8] Height of the letters in mm
initials = "CAD"

V = App.Vector

# 1. token, 2. handle made of a rectangle and a circle
token = Part.makeCylinder(diameter / 2, thickness)
handle_body = Part.makeBox(distance - diameter / 2 + rim, handle, thickness, V(diameter / 2 - rim, -handle / 2, 0))
loop_body = Part.makeCylinder(loop / 2, thickness, V(distance, 0, 0))
result = token.fuse([handle_body, loop_body]).removeSplitter()

# round the outer edges (before cutting anything out, that keeps it simple)
if fillet > 0:
    result = result.makeFillet(fillet, result.Edges)

# 3. recess, 4. hole for the ring
hollow = Part.makeCylinder(diameter / 2 - rim, 1, V(0, 0, thickness - recess))
ring_hole = Part.makeCylinder(hole / 2, thickness + 2, V(distance, 0, -1))
result = result.cut([hollow, ring_hole])

# 5. initials: FreeCAD's own font (osifont), 0.5 mm deep into the bottom of the recess
font = App.getResourceDir() + "Mod/TechDraw/Resources/fonts/osifont-lgpl3fe.ttf"
characters = Part.makeWireString(initials, font, letters, 0)
faces = [Part.Face(wires, "Part::FaceMakerBullseye") for wires in characters if wires]
if faces:
    text = Part.makeCompound(faces)
    text.scale(letters / text.BoundBox.YLength)       # exactly “letters” mm high
    centre = text.BoundBox.Center
    text.translate(V(-centre.x, -centre.y, thickness - 2 * recess))
    result = result.cut(text.extrude(V(0, 0, recess + 0.01)))

Part.show(result, "TrolleyToken")
```
<!--/BEISPIEL-->

</details>
