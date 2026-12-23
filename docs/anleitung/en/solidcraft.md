**Guide:** [Overview](README.md) · [Setup](einrichtung.md) · [FreeCAD](freecad.md) · SolidCraft ·
[PythonSCAD](pythonscad.md) · [OpenSCAD](openscad.md) · [Onshape](onshape.md) · [FEM](fem.md) · [Projects](aufgaben.md) ·
[Security](sicherheit.md) · [Teachers](lehrkraefte.md) · [Deutsch](../solidcraft.md)

# SolidCraft tab

*Example: shopping trolley token as a key ring*

[SolidCraft](https://solidcraft.io) is a free, parametric CAD program that you can also control with commands. The AI
writes a **list of commands**: create parameters, cylinder, box, sketch, text, extrusion. This is how people work in
the “big” CAD programs too, only there they use the mouse. Every command is one step in the design tree. The result
has real faces. That is why **STEP** export and [FEM](fem.md) work.

> **In NIT-CAD:** 📖 Guide → SolidCraft → **▶ Load and build the example**

![SolidCraft tab with the trolley token](../../../app/anleitung/en/img/solidcraft_modell.png?v=1.4.0)

## What a SolidCraft script looks like

Every line is a command with its settings. Numbers can be formulas with parameters, for example
`"thickness - recess"`. If a parameter changes, everything adjusts to it.

```json
{"command": "parameters.add",  "params": {"name": "thickness", "expression": "2.33 mm", "comment": "[1.5:0.01:4] Thickness"}}
{"command": "solid.cylinder",  "params": {"diameter": "diameter", "height": "thickness", "body_name": "Token"}}
{"command": "solid.cylinder",  "params": {"diameter": "hole", "height": "thickness + 2 mm", "base": ["distance", 0, -1], "operation": "cut"}}
{"command": "sketch.create",   "params": {"plane": "XY", "offset": "thickness - 2 * recess"}}
{"command": "sketch.text",     "params": {"text": "CAD", "at": [0, 0], "height": "letters", "align": "center"}}
{"command": "sketch.finish",   "params": {}}
{"command": "solid.extrude",   "params": {"distance": "recess + 0.01 mm", "operation": "cut"}}
```

`"operation": "join"` adds a body, `"cut"` cuts it out.

## Step by step

### 1. Choose the tab and prepare the AI

**SolidCraft** tab → **💬 To chat → Start prompt for SolidCraft**, or your teacher’s dialogue partner. The prompt
contains the most important SolidCraft commands, so that the AI does not make up its own.

### 2. Describe the part

> Design a shopping trolley token (diameter 23.25 mm, thickness 2.33 mm) with a recess 0.5 mm deep and a 2.5 mm rim.
> On the side there is a handle, 8 mm wide, with a loop (10 mm) and a 5 mm hole for the key ring, 20 mm from the
> centre. Put the initials “CAD” into the recess, 5 mm high and 0.5 mm deep. Give all dimensions as parameters.

### 3. Send it to CAD and look at it

Click **▶ Send to CAD** in the chat. NIT-CAD builds SolidCraft scripts straight away, because they only contain design
commands and no program code. The **Parameters** tab shows the sliders from the `parameters.add` commands. The
`comment` sets the range, e.g. `"[10:1:200] Width in mm"`.

![Parameter sliders in the SolidCraft tab](../../../app/anleitung/en/img/solidcraft_regler.png?v=1.4.0)

### 4. Find mistakes

- If something is wrong with a command, NIT-CAD tells you the **number of the step** and highlights the line of this
  command.
- **Send error to chat** passes the message on to the AI.
- NIT-CAD reports JSON errors with their line number before the build starts, for example a missing comma.
  AI models like to write comments (`//`) and extra commas. NIT-CAD removes these itself.

### 5. Share it

- **🖨 To …** (bottom right in the 3D view): opens the part directly in the slicer for the 3D printer.
- **📁 File:** STL and 3MF for 3D printing, STEP for other CAD programs, SVG and DXF for the laser cutter.
- **🧩 Open in SolidCraft:** saves the model as a SolidCraft design (`.sc`) and opens it in the SolidCraft program.
  There you can see the design tree and continue working with the mouse.
- **FEM** (at the bottom): [calculate the strength](fem.md).

## Good to know

- Commands for files, the program and settings (`file.…`, `doc.…`, `settings.…`, `plugin.…`) are blocked.
  NIT-CAD takes care of saving and exporting. Teachers can allow them under **⚙ Options → Security**.
- The built-in font (Liberation Sans) is only available in regular, not in bold.
- SolidCraft itself cannot calculate FEM. NIT-CAD does this with FreeCAD, using the STEP file of the model.

<details>
<summary><b>The complete example code</b> (<a href="../../../app/beispiele/en/chip_solidcraft.json">app/beispiele/en/chip_solidcraft.json</a>)</summary>

<!--BEISPIEL:chip_solidcraft.json-->
```json
{"commands": [
  {"command": "parameters.add", "params": {"name": "diameter", "expression": "23.25 mm", "comment": "[20:0.05:30] Diameter of the token in mm (€1 coin: 23.25)"}},
  {"command": "parameters.add", "params": {"name": "thickness", "expression": "2.33 mm", "comment": "[1.5:0.01:4] Thickness in mm (€1 coin: 2.33)"}},
  {"command": "parameters.add", "params": {"name": "rim", "expression": "2.5 mm", "comment": "[1:0.5:5] Width of the rim around the recess in mm"}},
  {"command": "parameters.add", "params": {"name": "recess", "expression": "0.5 mm", "comment": "[0.2:0.1:1] Depth of the recess in mm"}},
  {"command": "parameters.add", "params": {"name": "distance", "expression": "20 mm", "comment": "[15:1:40] Distance from token centre to loop centre in mm"}},
  {"command": "parameters.add", "params": {"name": "loop", "expression": "10 mm", "comment": "[6:0.5:16] Outer diameter of the loop in mm"}},
  {"command": "parameters.add", "params": {"name": "hole", "expression": "5 mm", "comment": "[2:0.5:8] Hole for the key ring in mm"}},
  {"command": "parameters.add", "params": {"name": "handle", "expression": "8 mm", "comment": "[4:0.5:12] Width of the handle in mm"}},
  {"command": "parameters.add", "params": {"name": "letters", "expression": "5 mm", "comment": "[3:0.5:8] Height of the letters in mm"}},
  {"command": "solid.cylinder", "params": {"diameter": "diameter", "height": "thickness", "base": [0, 0, 0], "body_name": "Token"}},
  {"command": "solid.box", "params": {"length": "distance - diameter / 2 + rim", "width": "handle", "height": "thickness", "corner": ["diameter / 2 - rim", "-handle / 2", 0], "operation": "join"}},
  {"command": "solid.cylinder", "params": {"diameter": "loop", "height": "thickness", "base": ["distance", 0, 0], "operation": "join"}},
  {"command": "solid.cylinder", "params": {"diameter": "diameter - 2 * rim", "height": "1 mm", "base": [0, 0, "thickness - recess"], "operation": "cut"}},
  {"command": "solid.cylinder", "params": {"diameter": "hole", "height": "thickness + 2 mm", "base": ["distance", 0, -1], "operation": "cut"}},
  {"command": "sketch.create", "params": {"plane": "XY", "offset": "thickness - 2 * recess"}},
  {"command": "sketch.text", "params": {"text": "CAD", "at": [0, 0], "height": "letters", "align": "center", "vertical_align": "middle"}},
  {"command": "sketch.finish", "params": {}},
  {"command": "solid.extrude", "params": {"distance": "recess + 0.01 mm", "operation": "cut"}}
]}
```
<!--/BEISPIEL-->

</details>
