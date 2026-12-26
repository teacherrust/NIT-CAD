![NIT-CAD – Designing with AI, instantly in 3D](docs/banner.png?v=1.6.0)

[![Version 1.6.0](https://img.shields.io/badge/Version-1.6.0-2b6cb0)](CHANGELOG.md) [![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE) [![Platform: Windows | Linux | macOS](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)](docs/anleitung/en/einrichtung.md) [![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)

[Deutsch](README.md) · **English**

# NIT-CAD

**Designing with AI – instantly in 3D.** NIT-CAD is a desktop app for lessons in science and technology (NIT-NwT),
technology and computer science, from year 8 (age 13). It connects AIS.chat, an AI chat for German schools (or other AI
assistants), with several CAD tools. On the left are real CAD programs with a 3D view, on the right is the AI chat (e.g.
AIS.chat). Students describe their part, the AI writes the code, and NIT-CAD immediately turns it into
a 3D body. Dimensions are changed with sliders. You can print the result as STL, pass it on as STEP
or, in upper secondary school, check its strength, vibration and heat with the
**finite element method (FEM)**.

![The NIT-CAD window: FreeCAD with the shopping trolley token on the left, the AI chat on the right](docs/bild_fenster_en.png?v=1.6.0)

## Contents

- [Features](#features)
- [Quick start](#quick-start)
- [Guide](#guide)
- [FEM for upper secondary school](#fem-for-upper-secondary-school)
- [Security](#security)
- [For teachers](#for-teachers)
- [For developers](#for-developers)
- [Licence and acknowledgements](#licence-and-acknowledgements)

## Features

| Tab | Language | Runs on | Result | FEM |
|---|---|---|---|---|
| **FreeCAD** | FreeCAD Python script (Part workbench) | this PC | STL, **STEP**, FreeCAD file | ✔ |
| **SolidCraft** | JSON command list (parameters, sketch, extrusion …) | this PC | STL, **STEP**, 3MF, SolidCraft design | ✔ |
| **PythonSCAD** | Python with simple basic shapes | this PC | STL, 3MF | – |
| **Onshape** | FeatureScript | Onshape server (API key) | feature in the Onshape document, STL | – |

- **Bar on the far left:** 💬 AI chat, 🌐 browser with an address bar, 📖 illustrated guide.
- **Code from the chat** goes into the right tab with one click (▶ Send to CAD). NIT-CAD recognises the
  language from the code.
- **Parameter sliders** are created from comments in the code. Every version is saved in the **History** with a preview
  picture.
- **Error messages** go to the chat with one click. The AI then improves its code.
- **What did the AI change?** New and changed lines are marked in blue in the code, with before and after if you wish.
- **💬 Explain this:** right-click on a line of code, and the AI explains exactly this line. Understanding instead of
  just copying.
- **Clear toolbars:** at the top 📁 File and the four tabs, below them only the buttons of the selected tab. Directly
  above the code: ↶ Undo, ↷ Redo, 📋 Paste, 📄 Copy and 💬 Explain this.
- **🖨 Straight to the slicer:** one click opens the model in the slicer of the 3D printer. NIT-CAD finds PrusaSlicer,
  UltiMaker Cura, Bambu Studio, OrcaSlicer, Creality Print, FlashPrint and many more by itself.
- **🔎 Print check:** before that, NIT-CAD checks whether the part fits on the print bed, lies flat and works without supports,
  and estimates the weight and the filament.
- **📏 Measure:** click on two points in the model and read the distance. Corners snap.
- **✂ Laser cutter:** a cut at one height or the full outline (shadow) as SVG or DXF, with lettering and
  recesses as blue engraving if you wish (dimensions in mm, engraving and holes first). For flat parts made of plywood,
  cardboard or acrylic.
- **📐 Technical drawing:** front view, top view and side view with dimensions (overall dimensions, position of the
  holes, steps, diameters and depths, radii, chamfers and angles), centre lines and a title block as a PDF (first-angle
  projection according to DIN ISO 5456-2). If you wish, with a section A–A and hatching. With FreeCAD, the edges are
  exact.
- **📦 Submission package:** code, model, picture and history with the student’s name in one ZIP file, for example for
  Moodle. It also includes a learning log as a PDF that shows how the design came about.
- **Project collection:** nine projects in three levels with check dimensions, hints and sample solutions, which one click
  loads into the right tab.
- **FEM for upper secondary school:** click on the fixed faces and the load faces, choose a material, calculate. The
  result shows stress, deformation and safety factor. It also covers natural frequencies (vibration) and heat.
- **Security:** Python code from the chat only runs after approval. Suspicious commands are marked.
- **Templates for teachers:** ready-made AIS.chat dialogue partners, one for each tool.
- **Portable CAD programs:** if you like, NIT-CAD downloads missing programs, without installation.
- **German and English:** the interface, guide, examples, projects, start prompts and dialogue partners are available in
  both languages. NIT-CAD follows the language of the operating system or your choice under ⚙ Options.
- **Light or dark:** NIT-CAD follows the colour scheme of the operating system, or always stays light or dark.
- **Easy to see for everyone:** a larger font for the projector (Ctrl + mouse wheel) and FEM colours for red-green colour
  blindness.
- **Installer and updates:** there is an installer for Windows, for school IT also as an MSI and an opsi package.
  NIT-CAD tells you about new versions and installs them itself if you wish.

## Quick start

**Windows, the easiest way:** download the installer `NIT-CAD-Setup-<version>.exe` under
[Releases](https://github.com/teacherrust/NIT-CAD/releases) and double-click it. Python is included, and you do not need
administrator rights. Continue with step 3. For school IT:
[silent installation and default settings](docs/anleitung/en/einrichtung.md#installer-for-school-it).

**All systems, from the source code:**

1. **Download:** under [Releases](https://github.com/teacherrust/NIT-CAD/releases), choose the latest version →
   *Source code (zip)*, and unpack it. Or with Git:
   ```
   git clone https://github.com/teacherrust/NIT-CAD.git
   ```
2. **Start:**

   | System | Starter |
   |---|---|
   | Windows | double-click `start.bat` |
   | Linux | `bash start.sh` (running `bash start.sh menue` once adds NIT-CAD to the app menu) |
   | macOS | double-click `start.command` (before that, run `chmod +x start.command start.sh` once) |

   At the first start, the script sets up the Python environment. This takes a few minutes.
3. **CAD program:** if one is missing, NIT-CAD offers to download a portable version.
4. **Get going:** open the 📖 **Guide** and load the example.

**Requirements:**

- Python 3.13 (Windows, not needed with the installer) or 3.10 or newer (Linux, macOS)
- at least one of these: [FreeCAD](https://www.freecad.org) 1.0 or newer (required for FEM),
  [SolidCraft](https://solidcraft.io), [PythonSCAD](https://pythonscad.org)
  or an [Onshape](https://www.onshape.com) account with an API key

Developed and tested on Windows 11. The starters for Linux and macOS are ready, but have not been tested much
yet. Feedback is welcome.

Everything else (portable programs, Onshape key, folders, keyboard shortcuts, problems):
**[Installation and setup](docs/anleitung/en/einrichtung.md)**.

## Guide

The illustrated guide uses one example throughout: a **shopping trolley token as a key ring**, in each of the
four programs. In NIT-CAD you find it under 📖 **Guide**. There, a button loads each example
directly. On GitHub:

| Page | Content |
|---|---|
| [Overview](docs/anleitung/en/README.md) | The window, how it works in six steps, which tab for what |
| [Installation and setup](docs/anleitung/en/einrichtung.md) | Starting, CAD programs, options, Onshape key, keyboard shortcuts, folders, help with problems |
| [FreeCAD](docs/anleitung/en/freecad.md) | Python script in professional CAD, STEP, FEM |
| [SolidCraft](docs/anleitung/en/solidcraft.md) | Parametric CAD with JSON commands |
| [PythonSCAD](docs/anleitung/en/pythonscad.md) | The easy way to get started: Python with basic shapes, loops and functions |
| [Onshape](docs/anleitung/en/onshape.md) | FeatureScript in industrial CAD |
| [FEM](docs/anleitung/en/fem.md) | Calculating strength, vibration and heat (upper secondary school): theory, how to use it, exercises |
| [Projects](docs/anleitung/en/aufgaben.md) | Nine parts in three levels, with check dimensions, hints and sample solutions |
| [Security](docs/anleitung/en/sicherheit.md) | Why AI code needs approval |
| [For teachers](docs/anleitung/en/lehrkraefte.md) | Ideas for lessons, dialogue partners, school computers, data protection |

![The guide in NIT-CAD](docs/bild_anleitung_en.png?v=1.6.0)

## FEM for upper secondary school

The FreeCAD and SolidCraft tabs have an extra tab called **FEM**:

1. In the 3D view, click on the fixed faces (blue) and the load faces (red).
2. Choose force and direction, material and mesh size.
3. **▶ Calculate FEM**: Gmsh creates the mesh for the part, CalculiX solves the equations, locally with FreeCAD.
4. The result shows the equivalent stress (von Mises) in colours, the deformation and the
   **safety factor S = R / σ<sub>max</sub>**.

You can also use **several forces at once** and calculate **natural frequencies** (example: a tuning fork with 440 Hz) and
the **temperature** in the part (example: a heat sink).

Checked with a bending beam fixed at one end (100 × 10 × 10 mm, steel, 100 N): FEM gives 59.6 N/mm² and
0.191 mm, the calculation by hand 60.0 N/mm² and 0.1905 mm.
→ **[FEM guide with theory and exercises](docs/anleitung/en/fem.md)**

![FEM with the shopping trolley token](docs/bild_fem_en.png?v=1.6.0)

## Security

AI code is a program, and programs can do more than build bodies.

- **FreeCAD and PythonSCAD** run real Python. Code from the chat or the browser only runs after someone
  has looked at it and clicked on **▶ Run**.
- Suspicious commands (deleting files, starting programs, internet access …) turn the bar **red**.
- **SolidCraft:** commands for files and the program are blocked.
- **Onshape:** the keys are stored on the computer in a protected way. Code is only sent when you click.

The check is a help, not a sandbox. The real protection is approval by a human.
→ **[Security in detail](docs/anleitung/en/sicherheit.md)**

## For teachers

Under **🎓 Teachers** there are four templates for AIS.chat dialogue partners: one each for FreeCAD, SolidCraft,
PythonSCAD and Onshape. Each field can be copied separately; the ready-made dialogue partners (they answer in
German) open directly in AIS.chat.
→ **[Ideas for lessons, dialogue partners, school computers](docs/anleitung/en/lehrkraefte.md)**

📄 **[Short introduction as a PDF](docs/NIT-CAD_Kurzvorstellung.pdf)** (in German): NIT-CAD on one page, with a QR code
for the download. To print or to pass on to colleagues.

## For developers

NIT-CAD is written in Python with [PySide6](https://doc.qt.io/qtforpython-6/) (Qt 6, QtWebEngine). The
3D view uses [three.js](https://threejs.org). The CAD programs run without a window as separate processes.

Comments and names in the source code are German. Issues and pull requests in English are welcome.

```
app/
  main.py              main window: layout, tabs, building, security approval, history, session, start
  fenster_leisten.py   bars at the top (📁 File, tabs, buttons of the tab) and the bar above the code
  fenster_chat.py      everything sent to the AI chat (errors, code, picture, Explain this, templates)
  fenster_code.py      font size, “What is new in the code”, difference between two versions
  fenster_weitergeben.py  FreeCAD, SolidCraft, Onshape, slicer (🖨), laser cutter, technical drawing
  fenster_datei.py     new, open, save, export, submission package
  fenster_updates.py   check for updates, ask, download, install
  fenster_basis.py     shared parts (name, examples, ModeState); einstellungen_dialog.py ⚙ Options
  selbsttest.py        python app/main.py --selbsttest
  config.py            settings (with the school’s defaults) and search for the CAD programs
  updater.py           find, download and install a new version (installer, ZIP folder, git)
  abgabe.py            submission package (ZIP with overview page and learning log PDF); abgabe_dialog.py its window
  slicer.py            find slicers (registry, program folders, /Applications, Flatpak, AppImage) and start them
  druckcheck.py        print check (print bed, contact area, parts, overhangs, weight); druck_dialog.py its window
  aenderungen.py       compare two versions; unterschied_dialog.py the window “Before / after”
  problem.py           report for “Report a problem”, without names, folders and keys; problem_dialog.py its window
  laser.py             laser cutter: cut, shadow, engraving as SVG/DXF; laser_dialog.py its window
  zeichnung.py         technical drawing: views, hidden edges, circles, dimensions, sheet, PDF;
                       zeichnung_merkmale.py (rounded edges, chamfers, angles), zeichnung_schilder.py (space for the
                       labels), zeichnung_schnitt.py (section A–A), zeichnung_runner.py (runs in freecadcmd: TechDraw),
                       zeichnung_dialog.py its window
  version.py           version number, author, licence
  sprache.py           German or English: t("deutsch", "englisch") at every text, datei() for whole pages
  modes.py             the four tabs, codeutil.py language detection
  renderer.py          starts PythonSCAD/FreeCAD/SolidCraft without a window
  freecad_runner.py    runs in freecadcmd: run the script, write STL/STEP
  solidcraft.py        check the JSON, blocked commands, match errors to lines
  onshape_client.py    Onshape API (FeatureScript, STEP/STL import)
  fem.py, fem_panel.py FEM: materials, controls, evaluation
  fem_runner.py        runs in freecadcmd: faces, Gmsh mesh, CalculiX, result as JSON
  sicherheit.py        checks Python code for suspicious commands
  theme.py             light and dark mode: colour tables, palette, switching while the app is running
  chat_panel.py        AI chat (“Send to CAD”); browser_panel.py, guide_panel.py
  portable.py          download and check portable CAD programs
  viewer/              3D view (three.js): model, choosing faces, measuring, FEM colours
  anleitung/           guide in the app (HTML, pictures); beispiele/ the examples and sample solutions
  lehrer_vorlagen.py   dialogue partner templates; prompts.py start prompts (English: prompts_en.py)
  dialogpartner/       instructions for the AIS.chat dialogue partners (text files)
                       subfolders en/ in anleitung/, beispiele/ and dialogpartner/: the English version
docs/anleitung/        guide for GitHub (Markdown); en/ in English
dev/
  anleitung_beispiele.py   puts the example code into both guides
  anleitung_bilder.py      creates all pictures of the guide again (--englisch: the English ones)
  logo.py                  creates the icons, nitcad.ico and the banner from app/icons/nitcad.svg
  flyer.py                 creates the short introduction docs/NIT-CAD_Kurzvorstellung.pdf from flyer/flyer.html
onshape_test.py            Onshape test without a window (≈ 6–8 calls; --loeschen cleans up)
tests/                     automatic tests (pytest), without CAD programs and without internet
installer/                 installer for Windows: nitcad.spec (PyInstaller), nitcad.iss (Inno Setup), build.py
.github/workflows/         tests.yml (Windows, Linux, macOS), installer.yml (builds the installer for each version)
```

**Tests:**

```
python -m pip install -r requirements-dev.txt
python -m pytest
```

The tests run on GitHub on Windows, Linux and macOS with every push. `python app/main.py --selbsttest`
starts the whole window, tries out the functions and exits with 0 (OK) or 1. If a
CAD program is installed, the self-test also builds an example.

**Texts in two languages:** Every visible text is written directly in the code as `t("deutsch", "englisch")`. A test
(`tests/test_sprache.py`) reports German texts without an English version and pages that are missing in English.

**Installer** (Windows, with [Inno Setup 6](https://jrsoftware.org/isdl.php)):

```
python -m pip install -r requirements-build.txt
python installer/build.py
```

This creates `dist/NIT-CAD-Setup-<version>.exe`. As soon as a version is published on GitHub, `installer.yml`
builds the installer and attaches it. The update check also finds it there. The version number is in
`app/version.py` and must match the tag (`v1.2.0` ↔ `1.2.0`).

**Contributing:** Open tasks are in the [task list (TODO.md)](TODO.md) (in German). Please report bugs and ideas as an
[issue](https://github.com/teacherrust/NIT-CAD/issues). Please send changes to the code as a pull request: the tests
then run automatically on Windows, Linux and macOS, and the maintainer checks and merges them. All changes
are listed in the [CHANGELOG](CHANGELOG.md) (in German).

## Licence and acknowledgements

NIT-CAD is available under the **[MIT licence](LICENSE)**. © 2026 Volker Rust.

- The “shopping trolley token” example follows the teaching unit *CAD 1 – Einfache Körper erstellen* by Frank
  Trittler and Kolja Meyer ([cad1-os.nwt-online.de](https://cad1-os.nwt-online.de), in German).
- The idea of “CAD with AI” comes from Tobias Schaffner and from
  [mintki.nitbw.de, chapter 8](https://mintki.nitbw.de/kapitel/08-cad-mit-ki.html) (in German).
- [three.js](https://threejs.org) (MIT licence) is in `app/viewer/vendor`, see
  [LICENSE-three.js.txt](app/viewer/vendor/LICENSE-three.js.txt).
- FreeCAD (LGPL), SolidCraft (MIT/Apache-2.0), PythonSCAD (GPL) are separate programs.
  NIT-CAD does not contain them. It starts the installed or downloaded version.
- Onshape is a product of PTC. NIT-CAD uses the public Onshape API with the user’s key.

**Maintainer:** Volker Rust ([@teacherrust](https://github.com/teacherrust)) – looks after the project, accepts
contributions and publishes new versions.

**Contributors:** Tobias Schaffner ([@schaffnerteacher](https://github.com/schaffnerteacher))
