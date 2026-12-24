**Guide:** [Overview](README.md) · Setup · [FreeCAD](freecad.md) · [SolidCraft](solidcraft.md) ·
[PythonSCAD](pythonscad.md) · [Onshape](onshape.md) · [FEM](fem.md) · [Projects](aufgaben.md) ·
[Security](sicherheit.md) · [Teachers](lehrkraefte.md) · [Deutsch](../einrichtung.md)

# Installation and setup

## Download

On the GitHub page, choose the latest version under **[Releases](https://github.com/teacherrust/NIT-CAD/releases)**.
There are two ways:

| Way | For whom | What you need |
|---|---|---|
| **Installer** `NIT-CAD-Setup-<version>.exe` | Windows, especially school computers | nothing, Python is included |
| **Source code (zip)** | Windows, Linux, macOS, USB stick, network drive | Python (see below) |

**Installer:** double-click it and choose whether to install NIT-CAD *for me only* (without administrator rights) or *for
all users*. After that, NIT-CAD is in the Start menu. For school IT, see
[Installer for school IT](#installer-for-school-it).

**Source code (zip):** Unpack the folder to any place you like: on the hard disk, a USB stick or a network drive.
You can also use **Code → Download ZIP** on the start page of the project.

## Starting NIT-CAD

With the installer: **NIT-CAD** in the Start menu. From the ZIP folder:

| System | Starter | Note |
|---|---|---|
| Windows | double-click `start.bat` | `start.bat debug` starts with a console window |
| Linux | `bash start.sh` in the terminal | run `bash start.sh menue` once, then NIT-CAD is in the app menu and starts with a click |
| macOS | double-click `start.command` in the Finder | run `chmod +x start.command start.sh` once in the terminal |

At the very first start and after an update, the script sets up the Python environment. This takes a few minutes; do not
close the window during this time. On Windows, the window stays open with a message if there is an error. Each system
gets its own environment folder (`.venv` on Windows, `.venv-linux`, `.venv-darwin`). So all three systems can use the
same NIT-CAD folder on a USB stick or a network drive.

On Linux, when you start with a click, a terminal window opens as long as there is still something to set up. It shows
the progress and, if something is missing, the command to install it. If NIT-CAD closes again right after the start, the
window stays open with the last messages. All messages are in `.venv-linux/letzter-start.log`.

### Linux and macOS without internet

Some school networks block the download server of pip (`files.pythonhosted.org`). In that case, get the Python packages
on another computer first and bring them with you:

```bash
pip download -d pakete -r requirements.txt
```

Put the folder `pakete` (packages) next to `start.sh`. `start.sh` then installs without internet. Another place works
too: `NITCAD_PAKETE="/path/to/pakete" bash start.sh`. The folder is remembered. Large packages may be split into parts
(`name.whl.teil00`, `name.whl.teil01`, …, e.g. with `split -b 20M -d -a 2 name.whl name.whl.teil`), and `start.sh` puts
them together again. The packages must match the system and the Python version: use the same Python version when you
download them, or specify `--python-version`.

## Requirements

- **Python** (only for the ZIP folder, the installer brings it along):
  - Windows: Python 3.13 ([python.org](https://www.python.org/downloads/))
  - Linux and macOS: Python 3.10 or newer
- **Linux only, additionally:**
  - on Debian/Ubuntu the package `python3-venv`
  - if `libxcb-cursor0` is missing, the window does not start:
    `sudo apt install python3-venv libxcb-cursor0`
- **At least one CAD program.** If you like, NIT-CAD downloads missing programs as portable versions (see below).

| Program | What for | Note |
|---|---|---|
| [FreeCAD](https://www.freecad.org) | FreeCAD tab, **FEM** in FreeCAD and SolidCraft | version 1.0 or newer, tested with 1.1 and 26.3 |
| [SolidCraft](https://solidcraft.io) | SolidCraft tab | from 0.61 |
| [PythonSCAD](https://pythonscad.org) | PythonSCAD tab | |
| [Onshape](https://www.onshape.com) account | Onshape tab | API key required (see below) |

Tabs written in grey are not available on this computer. The tooltip of the tab tells you what is missing.

## Finding CAD programs and portable versions

NIT-CAD looks for each program in this order:

1. the path from **⚙ Options** (if you have entered one)
2. **installed** on the computer:
   - Windows: Program Files folder or user installation
   - macOS: `/Applications`
   - Linux: program path, Snap or `/opt`
3. **portable version** in the folder `tools` next to NIT-CAD (`tools/freecad`, `tools/solidcraft`, `tools/pythonscad`)

If a program is missing, NIT-CAD offers **once** at the start to download a portable version:

- no installation, no administrator rights
- directly from the official GitHub pages of the projects
- the checksum is verified

Later you can do this at any time under **❓ Help → CAD programs**. There you will also find:

- which program was found and where it comes from (installed or portable)
- **Search again**, e.g. after an installation
- a link to the official website for a normal installation

| Program | Windows | Linux | macOS | Size approx. |
|---|---|---|---|---|
| FreeCAD | .7z | AppImage (will be unpacked) | .dmg | 360–770 MB, much more when unpacked |
| SolidCraft | portable .zip | .tar.gz | .dmg | 130–190 MB, about 530 MB when unpacked |
| PythonSCAD | .zip | AppImage (will be unpacked) | .dmg | 110–150 MB |

> **Tip for schools:** Fill the folder `tools` once and copy it to all computers together with NIT-CAD. Then nothing has
> to be downloaded any more. If the program folder is write-protected (network drive), downloads go into the
> user folder.

## Options

Under **⚙ Options** (bottom left):

- **AI chat address**: the default is `https://app.ais-chat.schule` (AIS.chat, an AI chat for German schools). The buttons
  next to it enter a ready-made address with one click: **AIS.chat** or **fobizz**, the fobizz login for students
  (`https://app.fobizz.com/go`). There the learners enter the code from the teacher’s AI classroom.
  Any other address works too. The login in the chat is remembered.
- **Sprache / Language**: *Automatic* follows the language of the operating system (German, otherwise English). *Deutsch*
  and *English* set the language. NIT-CAD restarts after the change. It changes the interface, the guide, the
  examples, the projects, the start prompts and the dialogue partner templates. Your own code and the history stay as
  they are.
- **Program paths**: If you leave them empty, NIT-CAD searches by itself.
- **Working folder**: Empty means `Documents\NIT-CAD`.
- **Appearance**: *Automatic* follows the light or dark mode of Windows (or macOS and Linux), *Light* and *Dark* set the
  colours. In dark mode, NIT-CAD also darkens the AI chat and other web pages. If something becomes hard to read, remove
  the tick for this.
- **Font in the code**: for the projector, 16 to 20 pt are easy to read. It is quicker with Ctrl + mouse wheel over the code.
- **FEM colours**: *Rainbow* (blue to red) or *Viridis* (purple to yellow), which is also clear for people with red-green
  colour blindness.
- **Updates**: see [Updates](#updates).
- **Security**: see [Security](sicherheit.md).
- **Onshape**: see below.

## Updates

When it starts, NIT-CAD checks on GitHub whether there is a new version, once a day at most. Under
**⚙ Options → Updates** there are three settings:

| Setting | What happens |
|---|---|
| *Tell me about new versions and ask* (default) | A window tells you about the new version, with a link “What’s new?”. With **Update now**, NIT-CAD downloads it, installs it and restarts. |
| *Download automatically and install on closing* | NIT-CAD downloads the new version in the background and installs it when you close the program. The lesson is not interrupted. |
| *Do not check for updates* | no check. **⚙ Options → Updates → Check now** still works. |

How the update is installed depends on how NIT-CAD got onto the computer:

- **Installer, for me only:** The new installer runs silently. It does not need administrator rights.
- **Installer, for all users:** This needs administrator rights. In schools, school IT takes care of it.
- **ZIP folder:** The program files are replaced. Settings, history, `tools` and the Python environment
  stay. Before that, the old version is backed up in the user folder (`update-sicherung`, meaning “update backup”).
- **MSI or opsi:** NIT-CAD does not check for updates itself. School IT distributes new versions.
- **Fetched with git:** NIT-CAD only tells you about the new version. Update with `git pull`, so that your own changes
  are not lost.

## Installer for school IT

Under [Releases](https://github.com/teacherrust/NIT-CAD/releases), every version from 1.6 on comes with three packages for
Windows, each with a checksum (`.sha256`). The content is the same:

| File | For whom? |
|---|---|
| `NIT-CAD-Setup-<version>.exe` | single computers, with or without administrator rights, also silently |
| `NIT-CAD-<version>.msi` | software deployment with MSI, for example group policies, Intune or baramundi |
| `nit-cad_<version>-1.opsi` | schools that use [opsi](https://opsi.org) |

### Setup file

The setup file knows the usual switches of Inno Setup and can be rolled out silently:

```
NIT-CAD-Setup-<version>.exe /VERYSILENT /ALLUSERS /NORESTART
```

| Switch | Meaning |
|---|---|
| `/ALLUSERS` | for all users, to `C:\Program Files\NIT-CAD` (administrator rights required) |
| `/CURRENTUSER` | only for the logged-in account, to `%LOCALAPPDATA%\Programs\NIT-CAD`, without administrator rights |
| `/DIR="…"` | a different program folder |
| `/TASKS="desktopicon"` | also an icon on the desktop |
| `/VERTEILT=1` | NIT-CAD does not check for updates itself, because school IT distributes them |

To uninstall: use *Apps* in the Windows settings, or silently with
`"C:\Program Files\NIT-CAD\unins000.exe" /VERYSILENT`. A new installer replaces the old version.

### MSI

```
msiexec /i NIT-CAD-<version>.msi /qn /norestart
```

The MSI always installs for all users, to `C:\Program Files\NIT-CAD`. `DESKTOPICON=1` puts an icon on the desktop (give it
again with every update), `INSTALLFOLDER="…"` chooses a different folder. A new version replaces the old one. To uninstall:
`msiexec /x NIT-CAD-<version>.msi /qn`.

The setup file and the MSI do not work together on the same computer: if NIT-CAD has already been installed for all users
with the setup file, the MSI stops (error 1603). In this case, remove the old installation first.

### opsi

Install the package on the opsi server, for example with `opsi-cli package install nit-cad_<version>-1.opsi` (older:
`opsi-package-manager -i …`). After that you can install and remove the product `nit-cad` on the clients. The property
`desktopicon` (`ja` = yes, `nein` = no) controls the icon on the desktop. If there is a `config.json` in the product’s folder
on the server (`/var/lib/opsi/depot/nit-cad/`), it is copied to the computer as the default settings with every installation.

> The opsi package is new and has not been tried out at a school yet. Please send feedback as an
> [issue](https://github.com/teacherrust/NIT-CAD/issues).

### Default settings of the school

**Default settings for all users:** A file `config.json` next to `NIT-CAD.exe` sets the defaults for all users of the
computer. Anything a user changes under ⚙ Options takes priority. Example:

```json
{
  "chat_url": "https://app.ais-chat.schule",
  "updates": "aus",
  "freecad_path": "C:\\Program Files\\FreeCAD 1.1\\bin\\freecadcmd.exe",
  "slicer": "flashprint"
}
```

Possible entries (as under [Options](#options)): `language` (`auto`, `de`, `en`), `chat_url`, `pythonscad_path`,
`freecad_path`, `solidcraft_path`, `work_dir`, `theme` (`auto`, `light`, `dark`), `updates` (`fragen` = ask, `automatisch` = automatic, `aus` = off), `code_schrift` (font size in pt), `fem_farben` (`regenbogen` = rainbow, `viridis`), `python_auto_run`, `solidcraft_allow_files`,
`software_webgl`. The environment variable `NITCAD_LANG` (`de` or `en`) takes priority over `language`.
School IT then distributes updates itself with each new installer.

**The school’s 3D printer:** `"druckbett": [250, 210, 220]` sets the width, depth and height in mm for the print check. Then
nobody has to choose the printer. `druck_material` (`PLA`, `PETG`, `ABS`, `ASA`, `TPU`) and `druck_fuellung` (infill in per
cent) go with it. `"druckcheck": false` switches off the check before the slicer.

**Slicer for the school’s 3D printer:** `slicer` sets the default slicer for the 🖨 button. Empty
means: the first one found. Possible values are `prusaslicer`, `cura`, `bambustudio`, `orcaslicer`, `crealityprint`,
`flashprint`, `orcaflashforge`, `crealityslicer`, `anycubic`, `elegooslicer`, `qidistudio`, `snapmakerorca`,
`luban`, `superslicer`, `ideamaker`, `simplify3d`, `mattercontrol`, `chitubox`, `lychee`, and also `system` (the
default program for STL files) and `eigenes` (your own choice: the program from `slicer_path`, e.g.
`"slicer_path": "D:\\Programs\\MySlicer\\slicer.exe"`). NIT-CAD looks for the slicers in the list of installed
programs and in the usual places (`C:\Program Files`, `%LOCALAPPDATA%\Programs`; macOS: `/Applications`;
Linux: commands, Flatpak and AppImages).

**Portable CAD programs** for everyone: create a folder `tools` next to `NIT-CAD.exe` and copy into it
what ❓ Help → CAD programs has downloaded on one computer (from `%LOCALAPPDATA%\NIT-CAD\NIT-CAD\tools`).

## Onshape API key

You only need this for the Onshape tab and for sending models to Onshape.

1. Log in to Onshape, then create an API key at [dev-portal.onshape.com/keys](https://dev-portal.onshape.com/keys).
   Permissions: read, write, delete.
2. In NIT-CAD, enter the Access Key and the Secret Key under **⚙ Options → Onshape**.
3. Click on **Test connection** (costs 1 call).

The keys are stored in a protected way:

- Windows: encrypted, only the same user can read them again
- macOS: in the keychain
- Linux: in the keychain if there is one, otherwise in a file that only the user can read

> Never copy the key into a chat or an email. If this has happened, delete the key in the developer portal and
> create a new one.

## Keyboard shortcuts

| Key | What it does |
|---|---|
| F5 / Ctrl+Enter | build the model, or run the approved code |
| Esc | cancel the build |
| Ctrl+1 … Ctrl+4 | FreeCAD / SolidCraft / PythonSCAD / Onshape tab |
| Ctrl+Shift+V | paste code from the clipboard (like 📋 Paste above the code) |
| Ctrl+Z / Ctrl+Y | in the code: undo / redo (like ↶ Undo and ↷ Redo above the code) |
| Ctrl+L | in the browser: jump to the address bar |
| Ctrl+S / Ctrl+O / Ctrl+N | save / open / new |
| Ctrl + mouse wheel (over the code), Ctrl+plus / Ctrl+minus | larger / smaller font in the code |
| Ctrl+0 | normal font size in the code |

On macOS, use ⌘ instead of Ctrl.

## Folders

- `Documents\NIT-CAD\verlauf`: the history, all versions with preview pictures (this folder keeps its German name)
- `Documents\NIT-CAD\FreeCAD`, `…\SolidCraft`: files that were opened with “Open in …”
- `Documents\NIT-CAD\FEM`: FEM analyses that were opened with “Open FEM in FreeCAD”
- `Documents\NIT-CAD\downloads`: downloads from the chat. Code files are opened automatically.
- `Documents\NIT-CAD\Submissions`: submission packages
- `Documents\NIT-CAD\3D-Print`: models that were passed to the slicer with the 🖨 button
- `Documents\NIT-CAD\Laser`: drawings for the laser cutter (SVG, DXF)
- `tools\`: portable CAD programs (next to `start.bat`; with the installer in the user folder)
- `config.json`: the settings (next to `start.bat`; with the installer in the user folder)
- User data (browser profile with the chat login, temporary files, `onshape.json`, backup before an update):
  - Windows: `%LOCALAPPDATA%\NIT-CAD\NIT-CAD`
  - macOS: `~/Library/Application Support/NIT-CAD/NIT-CAD`
  - Linux: `~/.local/share/NIT-CAD/NIT-CAD`

**Moving from “CAD-Werkbank”** (the earlier name): At the first start, NIT-CAD takes over the settings, the chat login,
the Onshape data and the folder `Documents\CAD-Werkbank` once. The old program data stays where it is as a
backup.

## If something does not work

**❓ Help → 🐞 Report a problem** puts together the version, the system and the error message, to copy or as a completed issue
on GitHub. NIT-CAD removes names, folders and keys first. Nothing is sent automatically.

| Problem | Solution |
|---|---|
| The 3D view stays empty | In `config.json`, set the entry `"software_webgl": true`. The view then works without the graphics driver, but more slowly. |
| A tab is grey | The program is missing: **❓ Help → CAD programs** → download the portable version, or enter the path under ⚙. |
| FEM: “Meshing takes too long” | Choose the “coarse” mesh or leave out very small details (lettering) for the calculation. |
| FEM: “not held firmly enough” | Choose more fixed faces so that the part cannot move freely. |
| The AI chat only shows “Es ist leider ein Fehler aufgetreten” (sorry, an error has occurred), even after reloading | The saved chat contains a code block that makes the AIS.chat page crash. Click on **🧹** (reset chat) at the top of the chat and log in again: this deletes the login and the stored data of the chat page. With a class code you are then a new student with a new chat; other pages in the built-in browser stay logged in. NIT-CAD now puts pasted code into a suitable code block by itself. |
| Onshape: “The API key is not valid” | Enter the keys again under ⚙ Options and check the permissions read/write/delete. |
| Windows: “No module named pip” at the start | The first setup was interrupted. Newer versions of `start.bat` repair this by themselves. Otherwise delete the folder `.venv` in the NIT-CAD folder and start `start.bat` again. |
| Linux: the window does not start | `sudo apt install libxcb-cursor0` (`start.sh` checks this and shows the command; under Wayland, NIT-CAD also starts without it). More messages: `.venv-linux/letzter-start.log` |
| Linux/macOS: “The packages could not be downloaded from the internet” | The school network blocks pip: bring the packages with you, see [without internet](#linux-and-macos-without-internet). |
