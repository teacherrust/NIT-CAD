**Guide:** [Overview](README.md) · [Setup](einrichtung.md) · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [OpenSCAD](openscad.md) · [Onshape](onshape.md) · [FEM](fem.md) · [Projects](aufgaben.md) ·
Security · [Teachers](lehrkraefte.md) · [Deutsch](../sicherheit.md)

# Security

Code from an AI is a program, and programs can do more than build bodies. That is why NIT-CAD treats the five tabs
differently: it depends on what their code could do to the computer.

| Tab | What the code can do | What NIT-CAD does |
|---|---|---|
| FreeCAD, PythonSCAD | real Python: read/delete files, start programs, access the internet | code from the chat or browser only runs after approval; check for suspicious commands |
| SolidCraft | design commands, plus file and program commands | file and program commands are blocked |
| OpenSCAD | only geometry | builds straight away |
| Onshape | runs on the Onshape server, uses up API calls | only sends after a click on ▶ Build |

## The yellow bar and the red bar

When FreeCAD or PythonSCAD code comes from the chat or the browser, it is **not** run yet. A **yellow bar** appears
above the code. Only a click on **▶ Run** (or F5) builds it. After that, the sliders can rebuild the model freely until
new code comes in from outside.

Before that, NIT-CAD checks the code for commands that a design does not need:

- `import os`, `sys`, `subprocess`, `shutil`, `socket` …
- opening, writing or deleting files (`open(`, `remove`, `rmtree` …)
- starting programs (`system`, `Popen` …)
- `eval`, `exec`, `__import__`, hidden access through `getattr` or `__…__`
- internet access, Base64 tricks
- saving and exporting on its own, `FreeCADGui`
- PythonSCAD commands that load code or files from outside (`nimport`, `osimport`, `osinclude`, `osuse`, `scad`)

If NIT-CAD finds something like this, the bar turns **red**. It names the lines, and the lines are marked in the code.
Anyone who wants to run the code anyway has to confirm this once more.

![Red check bar with suspicious lines](../../../app/anleitung/en/img/sicherheit_rot.png?v=1.4.0)

> **To be honest:** The check is a help, not a sandbox. Someone who really wants to can hide Python code in such a way
> that no rule notices it. The real protection is that a human looks at the code and approves it. It is worth
> talking about this briefly in class: why should you never run someone else’s code without reading it?

## Settings for teachers

Under **⚙ Options → Security** (both are switched off by default):

- **PythonSCAD and FreeCAD: run code from chat and browser straight away**: only if the check finds nothing. Convenient
  for courses that understand what they are doing.
- **SolidCraft: allow file commands**: e.g. for a computer science course that is supposed to write files itself with
  SolidCraft commands.

**Recommendation: leave both boxes empty.** PythonSCAD and FreeCAD scripts are real Python. On the computer they may do
anything the logged-in account may do: delete files, start programs, send data to the internet. An AI can make
mistakes, and pasted text or a web page can slip harmful code past it. Clicking **▶ Run** gives learners a moment to
look, and the check marks suspicious commands in red. A design never needs the SolidCraft file commands, because
NIT-CAD takes care of saving and exporting itself. The settings window in NIT-CAD explains this too.

## Onshape keys

- The keys are stored on the computer in a protected way: encrypted on Windows, in the keychain on macOS and Linux.
- The login details are only sent to `onshape.com`, even if there are redirects.
- Never copy keys into the chat. NIT-CAD never asks for them in the chat.
