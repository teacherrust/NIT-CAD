**Guide:** [Overview](README.md) · [Setup](einrichtung.md) · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [Onshape](onshape.md) · [FEM](fem.md) · Projects ·
[Security](sicherheit.md) · [Teachers](lehrkraefte.md) · [Deutsch](../aufgaben.md)

# Projects

*Nine parts in three levels · with check dimensions, hints and sample solution*

You design real everyday objects, from a name plate to a shelf bracket. Each project gives you the dimensions, a
learning goal and values to check your work. Only open the hints when you are stuck.

> In NIT-CAD you find this page under **📖 Guide → Projects**. There, the button **▶ Load sample solution** loads the
> solution straight into the right tab. Here on GitHub, the link takes you to the file.

| Level | Project | Tab | What you learn |
|---|---|---|---|
| 🟢 Level 1 · Getting started | [1 · Name plate](#project-1--name-plate) | PythonSCAD | Subtracting solids, lettering, parameters |
| 🟢 Level 1 · Getting started | [2 · Coaster](#project-2--coaster) | PythonSCAD | Cylinder, hollow, how round a circle is |
| 🟢 Level 1 · Getting started | [3 · Pen holder](#project-3--pen-holder) | FreeCAD | Boxes and cylinders in Python, calculating positions |
| 🟡 Level 2 · Intermediate | [4 · Phone stand](#project-4--phone-stand) | PythonSCAD | Rotating, joining, a condition with `if` |
| 🟡 Level 2 · Intermediate | [5 · Drill bit stand](#project-5--drill-bit-stand) | PythonSCAD | `for` loop, text made from numbers |
| 🟡 Level 2 · Intermediate | [6 · Bracket with chamfer](#project-6--bracket-with-chamfer-and-holes) | FreeCAD | Selecting edges, chamfer, holes in two directions |
| 🔴 Level 3 · Upper secondary | [7 · Shelf bracket](#project-7--shelf-bracket) | FreeCAD | Fillet, rib, comparing with FEM |
| 🔴 Level 3 · Upper secondary | [8 · Box with lid](#project-8--box-with-lid) | PythonSCAD | Functions, a fit with clearance |
| 🔴 Level 3 · Upper secondary | [9 · Honeycomb coaster](#project-9--coaster-with-a-honeycomb-pattern) | PythonSCAD | nested loops, a condition, geometry |

## How to work on the projects

1. **Make a sketch.** Draw the part on paper and write the dimensions next to it. Where is the origin?
2. **Design.** Write the code yourself or describe the part to the AI in the chat. Every project has an idea for the
   chat. If you do not understand a line, select it and click **💬 Explain this**.
3. **Check.** The size and the volume are shown at the bottom left of the 3D view. With **📏 Measure** (at the top of
   the 3D view) you click two points and read the distance, for example from hole to hole.
4. **Compare.** Only when your part is finished: **▶ Load sample solution**. It replaces the code in the tab.
   **↶ Undo** above the code brings your own code back, and the **History** tab lists every version.

> **Tip – small steps:** Design the part bit by bit and build it after every step. First only the plate, then
> the first hole, then the second. That way you find mistakes straight away.

## Level 1 · Getting started

### Project 1 · Name plate

🟢 **Level 1** · PythonSCAD

**Learning goal:** Subtract solids with `-` and join them with `|`, lettering with `text()`, dimensions as parameters.

**Task:** A plate for the door of your room or for your locker.

- plate 80 × 25 × 3 mm
- two holes Ø 4 mm for screws, the hole centres 6 mm from the left and right edge, in the middle of the width
- your name in the middle, 10 mm high, raised by 1 mm (it stands out on top)

**Check:** Size 80 × 25 × 4 mm. With 📏 Measure from the left edge of one hole to the left edge of the other: 68 mm.

<details><summary>Hint 1: The framework</summary>

```python
from openscad import *                                # always the first line

plate = cube([length, width, thickness])
drill = cylinder(d=hole, h=thickness + 2)
left_hole = drill.translate([margin, width / 2, -1])  # move it to its place

show(plate - left_hole)                               # plate minus hole
```

Every solid gets a name, and only `show(…)` displays the result. The cylinder sticks out by 1 mm at the bottom and at
the top. That way no paper-thin skin is left in the hole.
</details>

<details><summary>Hint 2: The lettering</summary>

```python
flat = text("Kim", size=10, halign="center", valign="center")
lettering = linear_extrude(flat, height=1)
lettering = lettering.translate([length / 2, width / 2, thickness])

show((plate - left_hole - right_hole) | lettering)    # | joins
```

`text()` is flat. Only `linear_extrude` turns it into a solid.
</details>

**Idea for the chat:**

> I would like to design a name plate in PythonSCAD: plate 80 × 25 × 3 mm, two holes Ø 4 mm, the hole centres 6 mm
> from the edge, my name 10 mm high and raised by 1 mm in the middle. Please make all dimensions parameters and explain
> briefly what each line does.

**Going further:** **✂ For the laser cutter** with engraving: The plate is cut (red), the name is engraved (blue).
Change the name: Does it still fit on the plate?

**Sample solution** (try it yourself first!): [`aufgabe1_namensschild_pythonscad.py`](../../../app/beispiele/en/aufgabe1_namensschild_pythonscad.py)

### Project 2 · Coaster

🟢 **Level 1** · PythonSCAD

**Learning goal:** Cylinders, making a hollow by subtracting, the variable `fn` (how round a circle becomes).

**Task:** A round coaster for glasses. A rim stops the drops.

- disc Ø 90 mm, 5 mm thick
- a hollow on top, 2 mm deep, with a rim 5 mm wide (so the hollow has Ø 80 mm)

**Check:** Size 90 × 90 × 5 mm, volume about 21.7 cm³.

<details><summary>Hint 1: Where does the hollow start?</summary>

The hollow is a flat cylinder that is subtracted from above. It starts at `thickness - depth` and sticks out by
1 mm at the top:

```python
hollow = cylinder(d=diameter - 2 * rim, h=depth + 1)
hollow = hollow.translate([0, 0, thickness - depth])
```
</details>

<details><summary>Hint 2: Corners instead of a circle?</summary>

PythonSCAD builds circles from polygons. `fn = 128` at the beginning makes 128 corners. Try `fn = 6`: Then the
coaster becomes a hexagon.
</details>

**Idea for the chat:**

> I need a coaster in PythonSCAD: Ø 90 mm, 5 mm thick, with a hollow 2 mm deep on top and a 5 mm rim. What does fn
> mean, and which value should I use?

**Going further:** **📁 File → 📐 Technical drawing**: In the front view the hollow is drawn with dashed lines, because
you cannot see it from the front. How many cm³ of material do you save with the hollow?

**Sample solution** (try it yourself first!): [`aufgabe2_untersetzer_pythonscad.py`](../../../app/beispiele/en/aufgabe2_untersetzer_pythonscad.py)

### Project 3 · Pen holder

🟢 **Level 1** · FreeCAD

**Learning goal:** Build solids in Python (`Part.makeBox`, `Part.makeCylinder`), calculate positions from dimensions.

**Task:** A block for six pens on your desk.

- block 60 × 40 × 50 mm (length × width × height)
- six holes Ø 10 mm from above, 40 mm deep, in two rows of three
- distance between the holes 18 mm, in both directions; the group is in the middle of the top face

**Check:** Size 60 × 40 × 50 mm, volume about 101.2 cm³. With 📏 Measure from the edge of one hole to the same edge of
the next hole: 18 mm.

<details><summary>Hint 1: Radius, not diameter</summary>

`Part.makeCylinder(radius, height, position)` needs the **radius**, that is `hole / 2`. The position is the centre of
the base: `App.Vector(x, y, z)`.
</details>

<details><summary>Hint 2: Where are the hole centres?</summary>

The centre of the top face is at x = 30, y = 20. The three holes of a row are at x = 30 − 18, 30 and 30 + 18. The two
rows are 9 mm in front of and behind the centre: y = 20 − 9 and 20 + 9. The hole starts at z = 50 − 40 = 10.
</details>

**Idea for the chat:**

> Write me a FreeCAD Python script (Part workbench) for a pen holder: block 60 × 40 × 50 mm, six holes Ø 10 mm and
> 40 mm deep from above, 2 rows of 3, distance 18 mm, centred. Please calculate the positions from the parameters, not
> with fixed numbers.

**Going further:** The **📐 Technical drawing** says “6× Ø10, 40 deep”. Under *Section*, choose the front view: now
you see the holes cut open. How thick is the floor? Add a third row: What is the largest `spacing` you can use so that a
wall of 2 mm is still left at the front and at the back?

**Sample solution** (try it yourself first!): [`aufgabe3_stiftehalter_freecad.py`](../../../app/beispiele/en/aufgabe3_stiftehalter_freecad.py)

## Level 2 · Intermediate

### Project 4 · Phone stand

🟡 **Level 2** · PythonSCAD

**Learning goal:** Rotate solids (`.rotate`) and join them (`|`), a condition with `if`.

**Task:** A stand that holds your phone at an angle. The charging cable goes through at the bottom.

- base plate 80 mm deep, 70 mm wide, 5 mm thick
- a lip at the front, 15 mm high, so that the phone does not slip off
- a backrest 22 mm behind the front edge: 90 mm long, 5 mm thick, at an angle of 65° to the table
- a cable slot in the middle, 12 mm wide, through the lip and the base up to the backrest. With `cable = 0` there is
  no slot.

**Check:** Size 80 × 70 × 86.6 mm, volume about 60.7 cm³.

<details><summary>Hint 1: Tilting the backrest</summary>

First build the backrest upright: `cube([thickness, width, backrest])`. Then `.rotate([0, 90 - angle, 0])` tilts it
backwards. It rotates around the origin, so `.translate(…)` only comes after that.
</details>

<details><summary>Hint 2: A slot only if you want one</summary>

```python
stand = base | front_lip | rest
if cable > 0:
    slot = cube([gap + 1, cable, lip + 2])
    stand = stand - slot.translate([-1, (width - cable) / 2, -1])
```

The indented lines only apply if the condition is true.
</details>

**Idea for the chat:**

> I would like to build a phone stand in PythonSCAD. First, only explain to me how to tilt a plate by 65° and why the
> order of translate and rotate matters. I will build the rest myself.

**Going further:** Use 📏 Measure to check the opening between lip and backrest: Does your phone fit with its case? Test
angles from 55° to 75° with the slider. What is the best way to place the part in the slicer (🖨)?

**Sample solution** (try it yourself first!): [`aufgabe4_handystaender_pythonscad.py`](../../../app/beispiele/en/aufgabe4_handystaender_pythonscad.py)

### Project 5 · Drill bit stand

🟡 **Level 2** · PythonSCAD

**Learning goal:** A `for` loop builds many similar parts. Calculating with the loop variable, text made from numbers
with `f"…"`.

**Task:** A block for eight drill bits from 3 to 10 mm. The diameter is written in front of each hole.

- eight holes: Ø 3, 4, 5 … 10 mm, each one 0.3 mm bigger (clearance), 15 mm deep
- distance between the hole centres 15 mm, the first and the last hole centre 10 mm from the end face
- block 25 mm wide and 20 mm high; the length follows from the number of holes
- the number (3, 4, …) in front of each hole, 4 mm high and engraved 0.6 mm deep

**Check:** Size 125 × 25 × 20 mm, volume about 57.6 cm³. Set `count` to 5: The block becomes 80 mm long.

<details><summary>Hint 1: The loop</summary>

```python
for i in range(count):              # i = 0, 1, 2, …
    d = smallest + i * step         # 3, 4, 5, …
    x = margin + i * spacing        # 10, 25, 40, …
    hole = cylinder(d=d + clearance, h=depth + 1)
    block = block - hole.translate([x, …, height - depth])
```

For the labels, `f"{d:g}"` turns the number into text: 3 becomes “3”, 3.5 becomes “3.5”.
</details>

<details><summary>Hint 2: The length of the block</summary>

There are `count - 1` distances between the first and the last hole centre. Then add the margin at both ends:
`length = (count - 1) * spacing + 2 * margin`
</details>

**Idea for the chat:**

> I am building a drill bit stand in PythonSCAD with a for loop. How do I write the number d as text in front of each
> hole, and how do I engrave it 0.6 mm deep into the top face?

**Going further:** First print a test piece with only three holes (`count = 3`). Do the drill bits fit? Then adjust
`clearance`. The **📐 Technical drawing** lists every diameter separately and combines the equal distances into one
dimension: “7× 15 (=105)”.

**Sample solution** (try it yourself first!): [`aufgabe5_bohrerstaender_pythonscad.py`](../../../app/beispiele/en/aufgabe5_bohrerstaender_pythonscad.py)

### Project 6 · Bracket with chamfer and holes

🟡 **Level 2** · FreeCAD

**Learning goal:** Join solids (`fuse`), find one particular edge and chamfer it, holes in two directions.

**Task:** A bracket of the kind that mechanical engineers often draw.

- base plate 60 × 40 × 8 mm; at the right-hand end an upright leg, 12 mm thick, overall height 30 mm
- a 3 mm chamfer on the inner top edge of the leg
- a vertical hole Ø 8 mm in the middle of the free part of the plate
- two fixing holes Ø 5 mm, each 8 mm from the left edge and from the front or back edge
- a horizontal cross hole Ø 6 mm through the leg, in the middle of the width and halfway up between the plate and the
  top edge

**Check:** Size 60 × 40 × 30 mm, volume about 28.5 cm³.

<details><summary>Hint 1: Finding the right edge</summary>

A solid has many edges (`result.Edges`). The one you need is right at the top (z = 30) and on the inside
(x = 60 − 12 = 48). Every edge knows its `BoundBox`: If `ZMin` and `ZMax` are 30 and `XMin` and `XMax` are 48, it is
the right one. Then: `result = result.makeChamfer(chamfer, [edge])`.
</details>

<details><summary>Hint 2: Drilling horizontally</summary>

The fourth value of `Part.makeCylinder` is the direction: `App.Vector(1, 0, 0)` drills in the x direction instead of
upwards.
</details>

**Idea for the chat:**

> In a FreeCAD Python script, how do I find the inner top edge of my bracket so that I can chamfer only this one edge
> with makeChamfer? Explain it using my code.

**Going further:** Here the **📐 Technical drawing** is calculated with FreeCAD: The chamfer (“3×45°”), the step and all
the holes appear in three views, with hidden edges dashed. Compare it with a drawing that you have made by hand.

**Sample solution** (try it yourself first!): [`aufgabe6_winkel_freecad.py`](../../../app/beispiele/en/aufgabe6_winkel_freecad.py)

## Level 3 · Upper secondary

### Project 7 · Shelf bracket

🔴 **Level 3** · FreeCAD + FEM

**Learning goal:** A fillet (`makeFillet`) and a rib made from a triangular face. Use FEM to show what each of them
achieves.

**Task:** An L-shaped bracket carries a shelf. One leg goes on the wall, one under the shelf.

- both legs 80 mm long, 30 mm wide, 5 mm thick
- a fillet with a radius of 4 mm in the inside corner
- a triangular rib in the middle, 4 mm thick, that reaches 50 mm along both legs. With `rib = 0` there is no rib.
- two screw holes Ø 5 mm in each leg at 3/4 of the leg length, to the left and right of the rib

**Check:** Size 80 × 30 × 80 mm, volume about 27 cm³.

<details><summary>Hint 1: The rib</summary>

Draw the triangle with four points (the last one is the same as the first), turn it into a face and extrude it across
the width:

```python
corners = [V(thickness, y0, thickness), V(rib_length, y0, thickness), V(thickness, y0, rib_length), V(thickness, y0, thickness)]
triangle = Part.Face(Part.makePolygon(corners))
result = result.fuse(triangle.extrude(V(0, rib_thickness, 0)))
```
</details>

<details><summary>Hint 2: How to calculate with FEM</summary>

Open the **FEM** tab at the bottom. With **📌 Choose fixed faces**, click the back of the vertical leg (it is against the
wall). With **➜ Choose load faces**, click the top of the horizontal leg (this is where the shelf lies). Force 100 N
downwards (about 10 kg of books), material PLA. You can find more in the [FEM guide](fem.md).
</details>

**Idea for the chat:**

> I have a shelf bracket in FreeCAD. Why does the stress become so high in a sharp inside corner (notch effect), and
> why does a fillet help? Explain it at sixth-form level.

**Going further (research task):** Calculate four cases and write the largest stress and the largest displacement in a
table: with and without the rib, with a fillet of 4 mm and with `fillet = 0`. What helps more? How much material does
the rib cost (volume)?

**Sample solution** (try it yourself first!): [`aufgabe7_regalwinkel_freecad.py`](../../../app/beispiele/en/aufgabe7_regalwinkel_freecad.py)

### Project 8 · Box with lid

🔴 **Level 3** · PythonSCAD

**Learning goal:** Write your own functions with parameters and use them several times. Fits: How much clearance does a
lid need?

**Task:** A box with a slip-on lid. Both parts lie side by side, just as they are printed.

- inside size of the box 60 × 40 × 25 mm, walls and floor 2 mm
- write a function `shell(l, w, h, t)` for a shell that is open at the top, with the inside size l × w × h and the wall
  thickness t
- the box is a shell; the lid is a shell too, 8 mm high, inside as big as the outside of the box plus 0.3 mm clearance
  on each side
- the lid lies 10 mm next to the box; the script shows the dimensions with `print`

**Check:** Size 142.6 × 48.6 × 27 mm, volume about 26.3 cm³. The **Messages** tab says:
“Box outside: 64.0 × 44.0 mm, lid inside: 64.6 × 44.6 mm”.

<details><summary>Hint 1: The shell</summary>

```python
def shell(l, w, h, t):
    outside = cube([l + 2 * t, w + 2 * t, h + t])
    inside = cube([l, w, h + 1]).translate([t, t, t])
    return outside - inside
```
</details>

<details><summary>Hint 2: The inside size of the lid</summary>

On the outside, the box is `l + 2 * t` long. The inside of the lid has to be bigger by 2 × clearance:
`shell(l + 2 * t + 2 * clearance, w + 2 * t + 2 * clearance, rim_h, t)`. The lid is not turned over; in the slicer it
lies with the open side facing up.
</details>

**Idea for the chat:**

> I am programming a box with a lid in PythonSCAD. How much clearance does a slip-on lid need in 3D printing so that it
> neither jams nor wobbles? Explain what a fit is.

**Going further:** Print two lids with 0.2 and 0.4 mm clearance. Which one fits better? Add a parameter `divider` to the
function that puts a dividing wall into the box.

**Sample solution** (try it yourself first!): [`aufgabe8_box_pythonscad.py`](../../../app/beispiele/en/aufgabe8_box_pythonscad.py)

### Project 9 · Coaster with a honeycomb pattern

🔴 **Level 3** · PythonSCAD

**Learning goal:** Two nested loops, a condition, the geometry of the hexagon (√3).

**Task:** A round coaster with hexagonal holes, like a honeycomb.

- disc Ø 100 mm, 4 mm thick; 6 mm of solid material at the edge
- cells 10 mm across flats (from side to side), with 2 mm of material between them
- rows at a distance of (10 + 2) · √3 / 2 mm, every second row shifted by half a cell
- only cells that fit completely into the circle; the script shows how many there are

**Check:** Size 100 × 100 × 4 mm, volume about 18.6 cm³. The **Messages** tab says “37 cells”.

<details><summary>Hint 1: A hexagonal hole</summary>

A cylinder with only 6 corners is a hexagon: `cylinder(r=r_corner, h=thickness + 2, fn=6)`. The radius goes to the
corner: `r_corner = cell / math.sqrt(3)`. With `.rotate([0, 0, 30])` one point faces up, and there are vertical sides
on the left and right. So the cells of a row lie side by side, and the next row is shifted and fits into the gaps.
</details>

<details><summary>Hint 2: Does the cell fit into the circle?</summary>

The centre of a cell may be at most `limit = diameter / 2 - rim - r_corner` away from the middle. `math.hypot(x, y)`
calculates the distance (Pythagoras’ theorem).
</details>

**Idea for the chat:**

> I am placing hexagons in shifted rows in PythonSCAD. Why is the distance between the rows (cell + bridge) · √3 / 2?
> Show me with a sketch made of text.

**Going further:** A solid disc would have π · 50² · 4 mm³ ≈ 31.4 cm³. What percentage of the material do the cells save?
Laser-cut the coaster (✂ For the laser cutter, from above): The file contains all 37 cells first, then the outer
circle.

**Sample solution** (try it yourself first!): [`aufgabe9_waben_pythonscad.py`](../../../app/beispiele/en/aufgabe9_waben_pythonscad.py)

## For teachers

- The sample solutions are in the folder [`app/beispiele/en`](../../../app/beispiele/en) (`aufgabe1_…` to `aufgabe9_…`).
  All dimensions are parameters and appear as sliders.
- Every project can be solved in a different tab, for example the pen holder in PythonSCAD or the name plate in
  SolidCraft. This is a good way to compare the programs.
- Handing in: **📁 File → 📦 Create submission package** with the title of the project. The **learning log (PDF)** shows
  how the design came about, and can also include the technical drawing.
- An idea for marking: Are the check dimensions right? Are all dimensions parameters? Can the student explain three
  lines of their own code?
