**Guide:** [Overview](README.md) · [Setup](einrichtung.md) · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [OpenSCAD](openscad.md) · [Onshape](onshape.md) · [FEM](fem.md) · [Projects](aufgaben.md) ·
[Security](sicherheit.md) · Teachers · [Deutsch](../lehrkraefte.md)

# For teachers

> **To pass on:** The [short introduction as a PDF](../../NIT-CAD_Kurzvorstellung.pdf) (in German) shows NIT-CAD on one
> page, with a QR code for the download. Useful for your department or for school IT.

## Ideas for lessons

| Level, subject | Tab | Idea |
|---|---|---|
| from year 7 (age 12), technology / science and technology (NwT) | OpenSCAD | Shopping trolley token, name plate, pen holder. The AI writes the code, the class changes it with sliders and prints it. |
| from year 7 (age 12), technology / science and technology (NwT) | all | Flat parts for the laser cutter: key rings, push-fit joints, cases made of 3 mm plywood. → [Laser cutter](README.md#laser-cutter-outline-as-svg-or-dxf) |
| lower secondary school (middle years), computer science | PythonSCAD | Loops and functions: a token for every name in the class, patterns with random numbers. |
| middle years / upper secondary school, science and technology (NwT) | FreeCAD, SolidCraft | Technical parts with rounded edges and holes, exchanging STEP files with Onshape. |
| upper secondary school, physics / science and technology (NwT) | FEM | Check a cantilever beam by calculation, compare materials, notch effect, lightweight construction. → [FEM](fem.md) |
| CAD course | Onshape | FeatureScript and the feature history of an industrial CAD program. |

## AIS.chat dialogue partners

AIS.chat is an AI chat for German schools. Under **🎓 Teachers** (bottom left) there are five templates:

| Template | What for |
|---|---|
| Design partner – FreeCAD | Python script in professional CAD, rounded edges, STEP, FEM |
| Design partner – SolidCraft | parametric CAD with sketch, extrusion and timeline; JSON commands; STEP, FEM |
| Design partner – PythonSCAD | computer science: variables, loops and functions |
| Design partner – OpenSCAD | easy start from year 7 (age 12); the AI writes the code, the class adjusts it with sliders |
| Design partner – Onshape | FeatureScript, feature history, working in an industrial CAD program |

### Ready-made dialogue partners in AIS.chat

These dialogue partners have already been set up in AIS.chat:

| Dialogue partner | Link |
|---|---|
| Free – deine CAD-Konstrukteurin (FreeCAD) | [open in AIS.chat](https://app.ais-chat.schule/characters/74a7e78d-ef0f-409b-ac15-618fabcdebb1) |
| Kim – deine CAD-Konstrukteurin (SolidCraft) | [open in AIS.chat](https://app.ais-chat.schule/characters/7f9043e2-c4bf-409a-9704-bdabdada3129) |
| Ronja – deine CAD-Konstrukteurin (PythonSCAD) | [open in AIS.chat](https://app.ais-chat.schule/characters/648dca8d-701c-4200-9db8-d71588d94a00) |
| Ranya – deine CAD-Konstrukteurin (OpenSCAD) | [open in AIS.chat](https://app.ais-chat.schule/characters/d432513e-0436-4817-886d-34b3a5a517ef) |
| Helene – deine CAD-Konstrukteurin (Onshape) | [open in AIS.chat](https://app.ais-chat.schule/characters/c089f04e-0145-4cc4-9ebe-6b23236d37c7) |

> **Note:** You must be logged in to AIS.chat as a teacher in the browser in which you open the link.
> If you are not logged in, you only see the login window for students after the click. In
> NIT-CAD you open the dialogue partners under **🎓 Teachers → Open ready-made in AIS.chat: …** or in the
> template window with **Open in AIS.chat**. Both open your default browser.

**Why one bot per tool and not one for everything?** These are five different languages. A bot that knows only
one of them does not mix them up, needs shorter instructions and writes much more reliable code.
The class only gets the link to the tool they are working with at the moment. NIT-CAD recognises the language from the
code and switches to the right tab by itself.

**Lessons in English and bilingual lessons:** The English version of NIT-CAD (**⚙ Options → Sprache / Language** →
*English*) provides English examples, projects, start prompts and templates, and the AI answers in English. The five
ready-made AIS.chat dialogue partners in the table above answer in German. So create your own dialogue partner with the
English template. This works in AIS.chat and in any other AI chat that allows custom assistants or a system prompt:

**How to set up a dialogue partner** (the interface of AIS.chat is German, so its German names are given here):

1. In NIT-CAD, choose **🎓 Teachers → Dialogue partner: …**. The template window stays open.
2. On the right, log in to AIS.chat as a teacher → **Dialogpartner** (dialogue partners) → create a new one.
3. Take over the fields of the template one after the other with **Copy** and paste them into the matching field:
   **Name des Dialogpartners** (name), **Kurzbeschreibung** (short description, 500 characters at most),
   **Instruktionen** (instructions, 50,000 characters at most) and **Einstiegsfrage** (opening question). The template
   window shows the number of characters for each field.
4. As **Sprachmodell** (language model), choose a large model, e.g. Claude Sonnet 5.5. It writes much more reliable
   code.
5. Test it yourself, e.g. with “a key ring with a hole”.
6. **Dialogpartner teilen** (share the dialogue partner): give the link or QR code to the class, and set the duration and
   the points budget.

The instructions have the same structure as the example in AIS.chat: simulated person, target group, context,
behaviour. After that come a command reference for the tool, rules for 3D printing, typical
error messages and a complete example. Commands and examples have been checked with the real programs;
for Onshape, the basic building blocks were checked live and the rest against the Onshape documentation.
They are also available as text files in the folder [app/dialogpartner/en](../../../app/dialogpartner/en).
When a template is improved (this is noted in the [CHANGELOG](../../../CHANGELOG.md), in German), you only need to copy
the field **Instruktionen** (instructions) again into your existing dialogue partner.

It also works without a dialogue partner: with **💬 To chat → Start prompt for …**, students send
a ready-made prompt to a normal chat.

## Submission package

With **📁 File → 📦 Create submission package**, students hand in their design. They enter their
name, class, task and a comment and choose what should go into the package. The result is a ZIP file,
e.g. `Submission_Lena_Meier_9b_FreeCAD_2026-12-11.zip`, which they upload to Moodle or another platform.
It is saved in `Documents\NIT-CAD\Submissions`.

| File in the package | Content |
|---|---|
| `overview.html` | A page for the browser with name, task, dimensions, picture, code and all versions from the history. A click on a version shows its code. The pictures are inside the page itself. |
| `info.txt` | The details as text |
| `code.py`, `code.scad`, … | the current code |
| `model.stl`, `model.step` | the model for printing or further editing (STEP only with FreeCAD and SolidCraft) |
| `view.png` | picture of the 3D view |
| `learning_log.pdf` | The learning log for printing or filing: details, the student’s own thoughts, picture, all versions with a preview picture and the changed lines of code (+/−), and the finished code at the end. Selected by default. |
| `drawing.pdf` | The technical drawing in three views with dimensions (only if ticked) |
| `history/` | all versions with preview pictures |

If the model does not match the code, there is a note in the overview. This happens, for example, when the code was
changed after the last build or contains an error. The history shows how the design came about:
How often was it improved, what came from the chat, what was changed with the sliders?

## Project collection

The [project collection](aufgaben.md) (in NIT-CAD under 📖 Guide → Projects) has nine projects in three levels,
from a name plate to a shelf bracket with FEM. Each project gives the learning goal, dimensions and check dimensions, and has
hints that you can unfold and a sample solution. In NIT-CAD, a button loads the solution into the right tab; the files
are in [`app/beispiele/en`](../../../app/beispiele/en) (`aufgabe1_…` to `aufgabe9_…`, “Aufgabe” means project).

## Setting up school computers

- **Windows:** The easiest way is the installer `NIT-CAD-Setup-<version>.exe` from the Releases page. It can also
  be rolled out silently to many computers, see [Installer for school IT](einrichtung.md#installer-for-school-it).
- Or copy the NIT-CAD folder to a network drive or to every computer. See [Setup](einrichtung.md).
- Fill the folder `tools` once with the portable CAD programs (❓ Help → CAD programs) and copy it along.
  Then nothing has to be downloaded during the lesson.
- For Onshape, use a school account with its own API key. The status bar shows the number of calls
  (2,500 calls per year with Education accounts).
- Security settings: see [Security](sicherheit.md).
- 3D printers: NIT-CAD finds the usual slicers by itself (PrusaSlicer, Cura, Bambu Studio, OrcaSlicer, Creality Print,
  FlashPrint and more). School IT sets the default slicer for the 🖨 button with `"slicer"` in
  `config.json`, see [Slicer for the school’s 3D printer](einrichtung.md#installer-for-school-it).
- Updates: NIT-CAD tells you about new versions. On managed computers, school IT can switch off the check with a
  default setting, see [Updates](einrichtung.md#updates).

## Data protection

- NIT-CAD itself does not collect any data and has no server of its own.
- The chat runs in the built-in browser on the page that is entered under ⚙ (default: AIS.chat, or fobizz with
  one click). The terms of that service apply.
- The Onshape tab sends the code to the Onshape account that the key belongs to.
- All other tabs and FEM do their calculations on your own computer.
- The update check asks github.com for the latest version once a day at most. NIT-CAD only sends
  its version number and, as with every visit to a website, the IP address. To switch it off: ⚙ Options → Updates →
  *Do not check for updates*.
- The submission package is created on your own computer. It is only uploaded if the student
  does this themselves.
