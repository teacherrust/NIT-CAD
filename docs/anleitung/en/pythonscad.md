**Guide:** [Overview](README.md) · [Setup](einrichtung.md) · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
PythonSCAD · [Onshape](onshape.md) · [FEM](fem.md) · [Projects](aufgaben.md) ·
[Security](sicherheit.md) · [Teachers](lehrkraefte.md) · [Deutsch](../pythonscad.md)

# PythonSCAD tab

*Example: shopping trolley token as a key ring*

In [PythonSCAD](https://pythonscad.org) you build solids with Python. There are basic shapes (`cube`, `cylinder`,
`sphere`, `text`): `.translate()` moves them, `|` joins them, `-` subtracts. That is enough for a surprising number of
parts. The code is short and easy to read, ideal for **getting started** and for **3D printing**.

On top of that you get everything Python can do: loops, lists, functions, random numbers. This is a good match for
**computer science lessons**, for example to make a name tag for every name in a list.

> **In NIT-CAD:** 📖 Guide → PythonSCAD → **▶ Load and build the example**

![PythonSCAD tab with the trolley token](../../../app/anleitung/en/img/python_modell.png?v=1.5.0)

## How the example is built

First add, then subtract. That is how you think in PythonSCAD:

```python
token       = cylinder(r=diameter / 2, h=thickness)
handle_body = cube([distance - diameter / 2 + rim, handle, thickness]).translate([diameter / 2 - rim, -handle / 2, 0])
loop_body   = cylinder(r=loop / 2, h=thickness).translate([distance, 0, 0])
body = token | handle_body | loop_body                # join

hollow = cylinder(r=diameter / 2 - rim, h=1).translate([0, 0, thickness - recess])
ring_hole = cylinder(r=hole / 2, h=thickness + 2).translate([distance, 0, -1])
show(body - hollow - ring_hole - lettering)           # subtract and show
```

This is the same order as in the teaching unit with Onshape: extrude a circle, cut the recess, add the handle, hole,
initials.

## Step by step

### 1. Choose the tab, prepare the AI, describe the part

**PythonSCAD** tab → **💬 To chat → Start prompt for PythonSCAD**, or your teacher’s dialogue partner.
Then:

> Design a shopping trolley token (diameter 23.25 mm, thickness 2.33 mm) with a recess 0.5 mm deep and a 2.5 mm rim.
> On the side there is a handle, 8 mm wide, with a loop (10 mm) and a 5 mm hole, 20 mm from the centre. Put the
> initials “CAD” into the recess, 0.5 mm deep. Give all dimensions as variables at the top of the code.

### 2. Send it to CAD, check it, run it

After **▶ Send to CAD** you see the yellow bar. PythonSCAD code is real Python and could also delete files or start
programs. That is why NIT-CAD only builds it after you have approved it.

![Yellow check bar in the PythonSCAD tab](../../../app/anleitung/en/img/python_pruefen.png?v=1.5.0)

- A part only needs `from openscad import *`, and maybe `import math` or `import random`.
- If `import os`, `subprocess`, `open(` or `eval` appears, the bar turns red. Then it is better to ask first.
- Once you have approved the code, you can use the sliders freely. The approval is valid until new code comes in from
  outside.

### 3. Play with the sliders

Every line like `thickness = 2.33  # [1.5:0.01:4] Thickness in mm` becomes a slider in the **Parameters** tab. The
numbers in the brackets are the smallest value, the step and the largest value. After that comes the description.

![Sliders made from the parameters in the code](../../../app/anleitung/en/img/python_regler.png?v=1.5.0)

Try it out: What happens if *rim* becomes larger than half the diameter? Why?

### 4. Learn to program

Good tasks for the chat:

> Turn the initials into a list of names and create a token for every name. Use a for loop to place all tokens side
> by side, 5 mm apart.

> Write a function token(name, diameter) that returns a finished token.

> Explain to me line by line what your code does.

### 5. Print it and share it

**🖨 To …** at the bottom right in the 3D view opens the part directly in the slicer, **📁 File → Export STL /
3MF** saves it as a file. The initials are 0.5 mm deep. With a 0.4 mm nozzle, that is 2–3 layers, which print well.

PythonSCAD works with triangle meshes instead of real faces. That is why there is no STEP and no FEM here. Use the
[FreeCAD](freecad.md) and [SolidCraft](solidcraft.md) tabs for that.

## Good to know

- `fn = 96` at the top of the code makes circles round. Higher values make the build slow.
- To subtract solids cleanly, you cut a little “too much”: the hole is 2 mm taller than the token and starts at
  −1 mm.
- Rounding edges is awkward in PythonSCAD. For rounded edges, the [FreeCAD](freecad.md) tab is better.
- **OpenSCAD code from the internet** (files ending in `.scad`): load it with **📁 File → Open**. NIT-CAD then offers
  to have the AI in the chat translate it into PythonSCAD.

<details>
<summary><b>The complete example code</b> (<a href="../../../app/beispiele/en/chip_pythonscad.py">app/beispiele/en/chip_pythonscad.py</a>)</summary>

<!--BEISPIEL:chip_pythonscad.py-->
```python
# Shopping trolley token with a loop for the key ring – PythonSCAD
# Idea: German teaching unit “CAD 1 – Einfache Körper erstellen” (F. Trittler, K. Meyer), cad1-os.nwt-online.de
# Same size as a €1 coin, so that the token fits into the shopping trolley.
from openscad import *

diameter = 23.25  # [20:0.05:30] Diameter of the token in mm (€1 coin: 23.25)
thickness = 2.33  # [1.5:0.01:4] Thickness in mm (€1 coin: 2.33)
rim = 2.5  # [1:0.5:5] Width of the rim around the recess in mm
recess = 0.5  # [0.2:0.1:1] Depth of the recess in mm
distance = 20  # [15:1:40] Distance from token centre to loop centre in mm
loop = 10  # [6:0.5:16] Outer diameter of the loop in mm
hole = 5  # [2:0.5:8] Hole for the key ring in mm
handle = 8  # [4:0.5:12] Width of the handle in mm
letters = 5  # [3:0.5:8] Height of the letters in mm
initials = "CAD"

fn = 96

# 1. token, 2. handle made of a rectangle and a circle
token = cylinder(r=diameter / 2, h=thickness)
handle_body = cube([distance - diameter / 2 + rim, handle, thickness]).translate([diameter / 2 - rim, -handle / 2, 0])
loop_body = cylinder(r=loop / 2, h=thickness).translate([distance, 0, 0])
body = token | handle_body | loop_body

# 3. recess, 4. hole, 5. initials
hollow = cylinder(r=diameter / 2 - rim, h=1).translate([0, 0, thickness - recess])
ring_hole = cylinder(r=hole / 2, h=thickness + 2).translate([distance, 0, -1])
lettering = linear_extrude(text(initials, size=letters, halign="center", valign="center",
                                font="Liberation Sans:style=Bold"), height=recess + 0.01)
lettering = lettering.translate([0, 0, thickness - 2 * recess])

show(body - hollow - ring_hole - lettering)
```
<!--/BEISPIEL-->

</details>
