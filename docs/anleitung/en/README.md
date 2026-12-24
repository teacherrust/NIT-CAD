**Guide:** Overview · [Setup](einrichtung.md) · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [Onshape](onshape.md) · [FEM](fem.md) · [Projects](aufgaben.md) ·
[Security](sicherheit.md) · [Teachers](lehrkraefte.md) · [Deutsch](../README.md)

# How NIT-CAD works

In the chat, you describe a part to the AI, for example a key ring. The AI writes the code for it.
NIT-CAD takes the code, builds it with a real CAD program and shows you the 3D body straight away.
After that you change dimensions with sliders, print the part or use [FEM](fem.md) to check whether it will hold.

> You can find the same guide in NIT-CAD under **📖 Guide**. There, buttons load the examples directly into the
> right tab.

![The NIT-CAD window with numbered areas](../../../app/anleitung/en/img/ueberblick.png?v=1.5.0)

| No. | Area | What is it for? |
|---|---|---|
| 1 | **Bar on the far left** | Chooses what you see on the right: 💬 AI chat, 🌐 Browser, 📖 Guide. A second click hides the right-hand side. At the bottom: 🎓 Teachers, ❓ Help, ⚙ Options. |
| 2 | **File and tabs** | 📁 File on the far left (new, open, save, STL/STEP, 3D printing, laser cutter, technical drawing, submission package). Next to it, one tab for each CAD program: FreeCAD, SolidCraft, PythonSCAD, Onshape. Each tab remembers its own code. |
| 3 | **Buttons of the tab** | Directly below the active tab: ▶ Build, **Live** (rebuild while you type), 💬 To chat, ☁️ Onshape and 🧩 open in the CAD program. |
| 4 | **3D view** | Left mouse button: rotate · right mouse button: move · mouse wheel: zoom. Top right: views and **📏 Measure**. At the bottom left you see the dimensions, at the bottom right the **🖨** button for the 3D printer. |
| 5 | **Code · Parameters · History · Messages · FEM** | The code, the sliders, all earlier versions, error messages and the strength calculation. Above the code: ↶ Undo, ↷ Redo, 📋 Paste, **Auto-paste**, 📄 Copy and 💬 Explain this. |
| 6 | **Right-hand side** | The AI chat (AIS.chat, an AI chat for German schools), a browser or the guide. |

## How it works in six steps

1. **Choose a tab.** Which program is the right one? The table below will help you. PythonSCAD and FreeCAD are good
   for getting started.
2. **Prepare the AI.** The AI needs to know which language to write its code in. There are two ways to tell it:
   - Your teacher has set up a dialogue partner for your program. Then you simply open its link.
   - Or you click on **💬 To chat → Start prompt for …**. NIT-CAD then puts a ready-made prompt into the
     input box of the chat. You have to send it yourself.
3. **Describe the part**, if possible with dimensions in mm, for example:
   > I would like to design a shopping trolley token as a key ring. The token is the same size as a €1 coin
   > (diameter 23.25 mm, 2.33 mm thick). On top it has a recess, 0.5 mm deep, with a 2.5 mm rim.
   > At the side there is a handle with a loop (10 mm) and a 5 mm hole for the key ring, 20 mm away from the
   > centre. My initials go into the recess, 0.5 mm deep. Please make all dimensions parameters.
4. **Take over the code.** The button **▶ Send to CAD** appears below every code block in the chat. If
   **Auto-paste** (above the code) is switched on, it is enough to copy the code. Otherwise **📋 Paste** fetches the
   code you have copied. If the new code was worse, **↶ Undo** brings back the old one. FreeCAD and
   PythonSCAD code is only built after a click on **▶ Run** (see [Security](sicherheit.md)).

   ![Code block in the chat with the button “Send to CAD”](../../../app/anleitung/en/img/chat_knopf.png?v=1.5.0)

5. **Look at it, change dimensions, improve it.**
   - In the **Parameters** tab you find sliders for all dimensions.
   - For bigger changes, ask in the chat, for example: “Make the handle 2 mm wider.”
   - If you get an error message, click on **Send error to chat**. The AI receives the message and corrects
     its code.
   - **Measuring:** Click on **📏 Measure** at the top right of the 3D view, then on two points of the body.
     NIT-CAD shows the distance and its parts in X, Y and Z. Corners snap, so you can measure exactly from edge to
     edge.
   - **What is new in the code?** When the AI sends an improved version, the changed lines are marked in **blue**; a red
     triangle at the edge shows where something was deleted. **▼ Next** jumps to the next change, **Before / after** shows
     both versions one below the other. In the **History**, a right-click shows the difference between two versions.
   - **Understand, don’t just copy:** Select lines in the code and click on **💬 Explain this** above the code
     (or right-click on the line). The AI explains exactly these lines, without writing new code.
   - **Is the chat stuck?** If the chat only shows “Es ist leider ein Fehler aufgetreten” (sorry, an error has
     occurred), reloading does not help. Click on **🧹** (reset chat) at the top of the chat and log in again, for
     example with your class code. Then you have a new chat. Your code on the left is kept.
   - **Something does not work?** **❓ Help → 🐞 Report a problem** puts together the version, the system and the error
     message, without your name. Copy the report and give it to your teacher.
6. **Print, laser-cut, pass on.**
   - **🖨 To Cura** (or another slicer) at the bottom right of the 3D view opens the model directly in the slicer
     of your 3D printer ([more](#3d-printers-and-laser-cutters)).
   - **📁 File → ✂ For the laser cutter** saves the outline as a drawing (SVG or DXF).
   - **📁 File → 📐 Technical drawing** draws the part in three views with dimensions as a PDF
     ([more](#technical-drawing)).
   - **📁 File → Export STL** saves the model as a file.
   - **STEP** for other CAD programs.
   - **🧩 Open in FreeCAD** or **Open in SolidCraft** to continue working with the mouse.
   - Every version you build is saved in the **History** automatically.
   - **📁 File → 📦 Create submission package** packs the code, the model, a picture, a learning log as a PDF and, if
     you like, the history into a ZIP file with your name, for example for Moodle
     ([more](lehrkraefte.md#submission-package)).

> **Practise:** The [project collection](aufgaben.md) has nine parts in three levels, with check dimensions, hints and
> sample solutions.

## Which tab for what?

| Tab | Language | Good for | STEP | FEM |
|---|---|---|:---:|:---:|
| [FreeCAD](freecad.md) | Python script (Part workbench) | technical parts, rounded edges, passing models on to other CAD programs | ✔ | ✔ |
| [SolidCraft](solidcraft.md) | list of design commands (JSON) | working like in “big” CAD: sketch, extrusion, hole | ✔ | ✔ |
| [PythonSCAD](pythonscad.md) | Python with simple basic shapes | getting started from year 7 (age 12), 3D printing, computer science: loops, lists, functions | – | – |
| [Onshape](onshape.md) | FeatureScript | cloud CAD, API key required | (✔) | – |

## 3D printers and laser cutters

### 3D printer: to the slicer with one click

A 3D printer needs a program that cuts the model into thin layers: the **slicer**. Once a model has been built,
the button **🖨 To …** appears at the bottom right of the 3D view, for example **🖨 To Cura**. One click
saves the model as an STL file in the folder `3D-Print` and opens it in the slicer. There you choose the printer, the
material and the supports and start printing.

NIT-CAD finds these slicers by itself:

- **PrusaSlicer, UltiMaker Cura, Bambu Studio, OrcaSlicer, Creality Print, FlashPrint** (Flashforge)
- Orca-Flashforge, Creality Slicer, Anycubic Slicer, ElegooSlicer, QIDI Studio, Snapmaker Orca, Snapmaker Luban,
  SuperSlicer, ideaMaker, Simplify3D, MatterControl
- CHITUBOX and Lychee for resin printers

If several are installed, use the **arrow ▾** on the button to choose one. NIT-CAD remembers your choice. If your
slicer is missing, take **Choose another program …** or **Default program for STL files**.

**🔎 Print check:** NIT-CAD checks the model before it goes to the slicer. Does it fit on the print bed? Does it lie flat? Is a
part floating in the air? Are there **overhangs**, which means faces that hang in the air without supports? NIT-CAD also
estimates the weight and the filament. If everything is fine, the slicer opens straight away. Otherwise a window with hints
appears, and the overhangs are orange in the 3D view. You may still print. The first time, you choose your printer; if it is
not in the list, you enter the size of the print bed. To start the check yourself, use **📁 File → 🔎 Print check**.

> **Tip:** The dimensions stay the same: 1 mm in the model is 1 mm in the slicer. If the part is in an awkward position
> in the slicer, turn it onto its largest flat side there.

### Laser cutter: outline as SVG or DXF

A laser cutter cuts flat sheets of plywood, cardboard or acrylic. It does not need a body, but a drawing with the
cutting lines. **📁 File → ✂ For the laser cutter (SVG, DXF)** (also in the arrow menu of the 🖨 button) makes such a
drawing:

- **Outline:** *Cut at one height* slices through the model, as if with a knife. *Shadow* takes the full outline, just
  like the shadow that the part casts when light shines on it from above. This is the right choice for parts with slopes
  or chamfers.
- **Direction of view:** usually *from above*. For a part that was designed standing upright, *from the front* or
  *from the side*.
- **Cut at:** best in the middle of the plate (this is the default setting). You move the position with the slider, and
  the preview shows the outline straight away.
- **Engraving (blue):** A second cut just below the top finds lettering and recesses. They go into the file as blue
  lines, and the laser only engraves them. NIT-CAD suggests the height itself.
- **Format:** **SVG** for most laser programs (LightBurn, Inkscape, xTool, Trotec Ruby), **DXF** for CAD and older
  laser programs (RDWorks, LaserCAD).

Cutting lines are red, engraving lines are blue. Both are as thin as a hair, and all dimensions are in millimetres. In
the file, the engraving comes first, then the holes, and the outer contour last. This way the laser cuts the inside
first, and the part only drops out at the end. You set power, speed and material in the program of the laser cutter:

| Program | File | What to watch out for |
|---|---|---|
| **LightBurn** | SVG or DXF | Every colour becomes a layer. Red: mode *Line* for cutting. Blue: *Fill* engraves the area, *Line* only the outline, both with low power. Move blue to the top of the layer list, then engraving comes first. Inside before outside is the default setting. |
| **xTool Creative Space** | SVG | If the program asks about the size: keep the original size. Every line colour is a separate layer; the program works from top to bottom. |
| **Trotec Ruby** | SVG | The material settings say which colour is cut and which is engraved. Usually red = cut, blue = engrave. Check this once with your teacher. |
| **RDWorks, LaserCAD** | DXF | Every colour becomes a layer. In the layer list, move blue above red and set low power for blue. |

> **Careful:** The laser cuts a flat outline. Slopes and rounded edges are lost, and lettering and recesses only remain
> as engraving. So for laser cutting, design a flat part that is as thick as your sheet, for example 3 mm.

## Technical drawing

**📁 File → 📐 Technical drawing (PDF)** draws the model you have built the way you learn it in technology lessons:
three views on an A4 sheet (first-angle projection according to DIN ISO 5456-2).

- At the top left the **front view**, below it the **top view**, and to the right of the front view the **view from the
  left**.
- **Dimensions:** the overall dimensions (width, height, depth), the position of the holes measured from the left or
  bottom edge, steps (for example wall thickness or foot height) and the diameters of the holes (equal ones are
  combined, for example “6× Ø10”). Equal distances are shown as one dimension (“7× 15 (=105)”), and blind holes are
  given with their depth (“Ø10, 40 deep”). Centre lines are drawn too.
- **Rounded edges, chamfers and angles:** radii (“4× R8”), chamfers (“1×45°”) and sloping edges (“30°”). If one size
  appears on many edges, it is given only once, with a note above the title block (“Rounded edges without a dimension:
  R1”).
- Hidden edges are dashed. If the drawing gets too crowded, you can switch them off.
- **Section A–A:** Under *Section*, choose the front view or the side view. NIT-CAD cuts through the part and takes the
  front half away: this shows how deep a hole is and how thick the walls are. Cut material is hatched, and hidden edges
  are left out. In the other view, the arrows and the letters **A** show where the part is cut. NIT-CAD suggests a
  position through the holes, and you can move it.
- At the bottom right the **title block** with title, name, class, date and scale. NIT-CAD chooses the scale itself
  (for example 1:1, 2:1 or 1:2), but you can also set it.

If FreeCAD is installed, it calculates the exact edges in the FreeCAD and SolidCraft tabs. In the other tabs,
NIT-CAD draws the edges from the triangle mesh and recognises circles by itself. The section view always comes from the
triangle mesh.

> **Careful:** An automatic drawing does not find every dimension. NIT-CAD leaves out dimensions for free-form shapes,
> lettering and repeating patterns (for example many fins). So check: is everything on the sheet that someone needs to
> make the part? Add missing dimensions by hand.

> **Tip:** Print the PDF at **actual size** (100 %), not with “fit to page”. Only then is the scale correct, and you can
> measure on the paper.

## The example: shopping trolley token

All tabs use the same example: a token the size of a €1 coin, so that it fits into the shopping trolley. It also has a
handle with a loop for the key ring, and your own initials in a recess. This makes it easy to compare the four programs
directly.

The idea comes from the teaching unit *CAD 1 – Einfache Körper erstellen* by Frank Trittler and Kolja Meyer
([cad1-os.nwt-online.de](https://cad1-os.nwt-online.de), in German). The example files are in
[`app/beispiele/en`](../../../app/beispiele/en).
