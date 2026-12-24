"""Konfiguration (config.json) und automatische Suche nach den CAD-Programmen.

Wo die Einstellungen liegen:
  Quelltext (start.bat/start.sh): config.json im Projektordner, wie bisher.
  Installiert (NIT-CAD.exe):      config.json im Benutzerordner (%LOCALAPPDATA%\\NIT-CAD\\NIT-CAD).
                                  Eine config.json neben NIT-CAD.exe sind Vorgaben der Schule (z. B. von der
                                  Schul-IT verteilt); eigene Einstellungen gehen vor, gespeichert wird nur,
                                  was davon abweicht.
  Umgebungsvariable NITCAD_CONFIG: eigene Datei (für Tests und den Selbsttest).

Reihenfolge der Suche (je Programm):
  1. in den Einstellungen eingetragener Pfad
  2. auf dem Rechner installiert (Windows, macOS, Linux)
  3. portable Version im Unterordner tools/<programm>/ (neben start.bat) oder im Benutzerordner
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from sprache import t

# FROZEN: mit dem Installer eingerichtet (PyInstaller). Dann liegen die Programmdateien in _internal/
# neben NIT-CAD.exe, und der Programmordner ist oft schreibgeschützt (C:\Program Files).
FROZEN = bool(getattr(sys, "frozen", False))
APP_DIR = Path(getattr(sys, "_MEIPASS", "")) if FROZEN else Path(__file__).resolve().parent
ROOT = Path(sys.executable).resolve().parent if FROZEN else APP_DIR.parent
DOC_ROOT = APP_DIR if FROZEN else ROOT      # README.md, LICENSE, docs/anleitung

IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"
IS_LINUX = not (IS_WIN or IS_MAC)


def user_data_dir() -> Path:
    """Wie QStandardPaths.AppLocalDataLocation für NIT-CAD – aber ohne Qt (wird vor dem Start gebraucht)."""
    home = Path.home()
    if IS_WIN:
        base = Path(os.environ.get("LOCALAPPDATA") or home / "AppData" / "Local")
    elif IS_MAC:
        base = home / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or home / ".local" / "share")
    return base / "NIT-CAD" / "NIT-CAD"


def config_paths() -> tuple[Path | None, Path]:
    """(Vorgaben der Schule oder None, eigene Einstellungen)."""
    env = os.environ.get("NITCAD_CONFIG")
    if env:
        return None, Path(env)
    if FROZEN:
        return ROOT / "config.json", user_data_dir() / "config.json"
    return None, ROOT / "config.json"

TOOL_NAMES = {"pythonscad": "PythonSCAD", "freecad": "FreeCAD", "solidcraft": "SolidCraft"}
TOOL_KINDS = ("freecad", "solidcraft", "pythonscad")

# Fertige KI-Chat-Adressen für ⚙ Optionen: (Knopf, Adresse, Erklärung deutsch/englisch). Ein Klick trägt die Adresse ein.
CHAT_PRESETS = (
    ("AIS.chat", "https://app.ais-chat.schule",
     ("AIS.chat – Anmeldung mit dem Schul-Login (z. B. VIDIS)", "AIS.chat – log in with the school login (e.g. VIDIS)")),
    ("fobizz", "https://app.fobizz.com/go",
     ("Schüler-Login von fobizz – die Lernenden geben den Code aus dem KI-Klassenraum der Lehrkraft ein",
      "fobizz login for pupils – learners enter the code from the teacher’s AI classroom")),
)

DEFAULTS: dict = {
    # Adresse des KI-Chats, der rechts angezeigt wird (fertige Adressen: CHAT_PRESETS)
    "chat_url": "https://app.ais-chat.schule",
    # Leer lassen = automatisch suchen
    "pythonscad_path": "",
    "freecad_path": "",
    "solidcraft_path": "",
    # Arbeitsordner (Verlauf, Exporte). Leer = Dokumente/NIT-CAD
    "work_dir": "",
    # Code aus der Zwischenablage automatisch übernehmen
    "auto_clipboard": True,
    # Sprache: "auto" (Deutsch auf einem deutschen Betriebssystem, sonst Englisch), "de" oder "en" (sprache.py)
    "language": "auto",
    # Farben: "auto" (wie das Betriebssystem), "light" (hell) oder "dark" (dunkel)
    "theme": "auto",
    # im Dunkelmodus auch KI-Chat und Webseiten abdunkeln
    "web_dark": True,
    # Schriftgröße im Code (Punkt); am Beamer sind 16 bis 20 gut lesbar. Auch mit Strg + Mausrad über dem Code
    "code_schrift": 11,
    # FEM-Farbskala: "regenbogen" (blau bis rot, wie in FEM-Programmen üblich) oder "viridis" (auch bei
    # Rot-Grün-Schwäche gut zu unterscheiden)
    "fem_farben": "regenbogen",
    # Abbruch einer Berechnung nach x Sekunden
    "render_timeout_s": 120,
    # Zusätzliche Kommandozeilen-Argumente
    "pythonscad_extra_args": [],
    # Nur setzen, wenn die 3D-Ansicht auf einem Rechner ohne Grafiktreiber leer bleibt
    "software_webgl": False,
    # Updates: "fragen" (neue Version melden), "automatisch" (laden und beim Schließen einspielen), "aus"
    "updates": "fragen",
    # 3D-Druck: Slicer für den Knopf „🖨“. Leer = der erste gefundene. Möglich sind z. B. "prusaslicer", "cura",
    # "bambustudio", "orcaslicer", "crealityprint", "flashprint" (alle in app/slicer.py), "system" (Standardprogramm
    # für STL-Dateien) oder "eigenes" (das Programm aus slicer_path)
    "slicer": "",
    "slicer_path": "",
    # Druck-Check: vor dem Öffnen im Slicer prüfen, ob das Teil auf den Drucker passt
    "druckcheck": True,
    # Druckbett [Breite, Tiefe, Höhe] in mm. Leer = noch nicht eingestellt (NIT-CAD fragt beim ersten Mal)
    "druckbett": [],
    # Material (PLA, PETG, ABS, ASA, TPU) und Füllung in Prozent: für Gewicht und Filament
    "druck_material": "PLA",
    "druck_fuellung": 20,
}


def _read_json(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(t("Die Datei muss ein JSON-Objekt { … } enthalten.",
                           "The file must contain a JSON object { … }."))
    return data


def load_config() -> dict:
    """Voreinstellungen ← Vorgaben der Schule ← eigene Einstellungen."""
    school, own = config_paths()
    base = dict(DEFAULTS)
    if school and school.exists():
        try:
            base.update(_read_json(school))
        except Exception as exc:  # fehlerhafte Vorgaben: ohne sie starten
            print(t(f"Vorgaben {school} konnten nicht gelesen werden: {exc}",
                    f"The school’s default settings {school} could not be read: {exc}"), file=sys.stderr)
    cfg = dict(base)
    if own.exists():
        try:
            cfg.update(_read_json(own))
        except Exception as exc:  # fehlerhafte Datei nicht überschreiben, nur melden
            print(t(f"config.json konnte nicht gelesen werden: {exc}",
                    f"config.json could not be read: {exc}"), file=sys.stderr)
            cfg["_config_error"] = str(exc)
    cfg["_base"] = base
    return cfg


def save_config(cfg: dict) -> None:
    """Speichert nur, was von den Voreinstellungen (und Vorgaben der Schule) abweicht."""
    _school, own = config_paths()
    base = cfg.get("_base") or DEFAULTS
    data = {k: v for k, v in cfg.items() if not k.startswith("_") and (k not in base or base[k] != v)}
    own.parent.mkdir(parents=True, exist_ok=True)
    own.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def portable_dirs(data_dir: Path | None = None) -> list[Path]:
    """Orte für portable Programme: zuerst neben dem Programm, sonst im Benutzerordner
    (falls der Programmordner schreibgeschützt ist, z. B. auf einem Schul-Netzlaufwerk).
    Installiert: zuerst der Benutzerordner – ein tools-Ordner neben NIT-CAD.exe (z. B. von der Schul-IT)
    wird trotzdem gefunden."""
    dirs = [ROOT / "tools"]
    if data_dir:
        dirs.append(Path(data_dir) / "tools")
        if FROZEN:
            dirs.reverse()
    return dirs


# ---------------------------------------------------------------- Werkzeuge

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


@dataclass
class ToolInfo:
    kind: str                      # "pythonscad", "freecad" oder "solidcraft"
    path: str = ""
    version: str = ""
    args: list = field(default_factory=list)   # aus den Fähigkeiten abgeleitete Argumente
    has_export_format: bool = False
    manifold: bool = False
    prefix: list = field(default_factory=list)  # Argumente direkt hinter dem Programm
    source: str = ""               # "eingestellt" | "installiert" | "portabel"
    gui: str = ""                  # FreeCAD/SolidCraft: Programm mit Oberfläche

    @property
    def ok(self) -> bool:
        return bool(self.path)

    @property
    def cmd(self) -> list:
        return [self.path, *self.prefix]

    @property
    def label(self) -> str:
        name = TOOL_NAMES[self.kind]
        if not self.ok:
            return t(f"{name}: nicht gefunden", f"{name}: not found")
        extra = " · Manifold" if self.manifold else ""
        port = t(" (portabel)", " (portable)") if self.source == "portabel" else ""
        return f"{name} {self.version}{extra}{port}"


def _run(cmd: list, *args: str) -> str:
    try:
        r = subprocess.run([*cmd, *args], capture_output=True, text=True, timeout=60,
                           creationflags=NO_WINDOW, encoding="utf-8", errors="replace")
        return (r.stdout or "") + (r.stderr or "")
    except Exception:
        return ""


def _prefer_console(path: str) -> str:
    """Unter Windows liefert pythonscad.com (Konsolenvariante) zuverlässig Ausgaben."""
    p = Path(path)
    if p.suffix.lower() == ".exe":
        com = p.with_suffix(".com")
        if com.exists():
            return str(com)
    return str(p)


def _is_exe(p: str) -> bool:
    return os.path.isfile(p) and (IS_WIN or os.access(p, os.X_OK))


def _version_key(v: str) -> tuple:
    return tuple(int(n) for n in re.findall(r"\d+", v)[:4]) or (0,)


# -- installierte Programme

def _installed_candidates(kind: str) -> list[str]:
    home = str(Path.home())
    if IS_WIN:
        names = {"pythonscad": ["pythonscad"], "freecad": ["freecadcmd"],
                 "solidcraft": ["solidcraft-cli"]}[kind]
        bases = [os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramW6432", ""),
                 os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                 os.environ.get("LOCALAPPDATA", ""),                          # Installation „nur für mich“
                 os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs")]
        pats = {"pythonscad": [r"PythonSCAD*\pythonscad.com", r"PythonSCAD*\pythonscad.exe",
                               r"PythonSCAD*\openscad.com", r"PythonSCAD*\openscad.exe"],
                "freecad": [r"FreeCAD*\bin\freecadcmd.exe", r"FreeCAD*\bin\FreeCADCmd.exe"],
                "solidcraft": [r"SolidCraft*\solidcraft-cli.exe"]}[kind]
    elif IS_MAC:
        names = {"pythonscad": ["pythonscad"], "freecad": ["freecadcmd", "FreeCADCmd"],
                 "solidcraft": ["solidcraft-cli"]}[kind]
        bases = ["/Applications", os.path.join(home, "Applications")]
        pats = {"pythonscad": ["PythonSCAD*.app/Contents/MacOS/*"],
                "freecad": ["FreeCAD*.app/Contents/Resources/bin/freecadcmd",
                            "FreeCAD*.app/Contents/Resources/bin/FreeCADCmd"],
                "solidcraft": ["SolidCraft*.app/Contents/MacOS/solidcraft-cli"]}[kind]
    else:
        names = {"pythonscad": ["pythonscad"],
                 "freecad": ["freecadcmd", "FreeCADCmd", "freecad.cmd"], "solidcraft": ["solidcraft-cli"]}[kind]
        bases = ["/snap/bin", "/usr/local/bin", "/opt", os.path.join(home, ".local", "bin")]
        pats = {"pythonscad": ["pythonscad", "pythonscad*/bin/pythonscad"],
                "freecad": ["freecadcmd", "freecad.cmd", "freecad*/bin/freecadcmd", "FreeCAD*/bin/freecadcmd"],
                "solidcraft": ["solidcraft-cli", "solidcraft.cli", "solidcraft*/bin/solidcraft-cli"]}[kind]
    found = [w for n in names if (w := shutil.which(n))]
    for base in bases:
        if base:
            for pat in pats:
                found += glob.glob(os.path.join(base, pat))
    if kind == "pythonscad" and IS_MAC:
        found = [f for f in found if "scad" in Path(f).name.lower()]
    return _unique(found)


def _unique(paths: list[str]) -> list[str]:
    result, seen = [], set()
    for f in paths:
        f = _prefer_console(f) if IS_WIN else f
        key = os.path.normcase(os.path.abspath(f))
        if key not in seen and _is_exe(f):
            seen.add(key)
            result.append(f)
    return result


# -- portable Programme (tools/<programm>/…)

_SKIP_DIRS = {"lib", "lib64", "mod", "share", "data", "doc", "ext", "include", "site-packages",
              "translations", "plugins", "qml", "libexec", "frameworks", "examples", "libraries", "locale",
              "fonts", "color-schemes", "_download"}


def _walk(base: Path, max_depth: int = 6):
    base_depth = len(base.parts)
    for root, dirs, files in os.walk(base):
        depth = len(Path(root).parts) - base_depth
        dirs[:] = [d for d in dirs if d.lower() not in _SKIP_DIRS and depth < max_depth]
        yield Path(root), files


def _portable_candidates(kind: str, dirs: list[Path]) -> list[str]:
    found = []
    for d in dirs:
        # tools/<programm>/…  sowie (ältere Ablage) tools/PythonSCAD-…/ direkt
        roots = [d / kind] + [p for p in d.glob(f"{TOOL_NAMES[kind]}*") if p.is_dir()] if d.exists() else []
        for r in roots:
            if not r.exists():
                continue
            for root, files in _walk(r):
                low = {f.lower(): f for f in files}
                sroot = str(root).replace("\\", "/")
                if kind == "solidcraft":
                    w = "solidcraft-cli.exe" if IS_WIN else "solidcraft-cli"
                    if w in low:
                        found.append(str(root / low[w]))
                elif IS_WIN:
                    want = {"pythonscad": ["pythonscad.com", "pythonscad.exe", "openscad.com", "openscad.exe"],
                            "freecad": ["freecadcmd.exe"]}[kind]
                    found += [str(root / low[w]) for w in want if w in low]
                elif IS_MAC:
                    if kind == "freecad" and sroot.endswith("Contents/Resources/bin") and "freecadcmd" in low:
                        found.append(str(root / low["freecadcmd"]))
                    elif kind != "freecad" and sroot.endswith("Contents/MacOS"):
                        found += [str(root / f) for f in files if "scad" in f.lower()]
                else:
                    if kind == "freecad":
                        for w in ("freecadcmd-werkbank", "freecadcmd"):
                            if w in low:
                                found.append(str(root / low[w]))
                    else:
                        if "AppRun" in files and "squashfs-root" in sroot:
                            found.append(str(root / "AppRun"))
                        found += [str(root / f) for f in files if f.lower() in (kind, "openscad")]
    return _unique(found)


def _gui_for(kind: str, cmd_path: str) -> str:
    if kind not in ("freecad", "solidcraft") or not cmd_path:
        return ""
    p = Path(cmd_path)
    if kind == "solidcraft":
        if IS_MAC and ".app/Contents/MacOS" in str(p):
            return str(p.parents[2])           # SolidCraft.app (wird mit „open“ gestartet)
        names = ("solidcraft.exe", "SolidCraft.exe") if IS_WIN else ("solidcraft", "SolidCraft")
        for n in names:
            if (p.parent / n).exists():
                return str(p.parent / n)
        if IS_LINUX and p.name == "solidcraft.cli" and Path("/snap/bin/solidcraft").exists():
            return "/snap/bin/solidcraft"
        return ""
    if IS_MAC and "Contents/Resources/bin" in str(p).replace("\\", "/"):
        gui = p.parents[2] / "MacOS" / "FreeCAD"
        return str(gui) if gui.exists() else ""
    names = ("freecad.exe", "FreeCAD.exe") if IS_WIN else ("freecad-werkbank", "AppRun", "freecad", "FreeCAD")
    for d in (p.parent, p.parent.parent):
        for n in names:
            g = d / n
            if g.exists():
                return str(g)
    return ""


def freecad_gui(cmd_path: str) -> str:
    """Zur Konsolenversion von FreeCAD die Programmoberfläche suchen."""
    return _gui_for("freecad", cmd_path)


def probe(kind: str, path: str, source: str = "") -> ToolInfo:
    info = ToolInfo(kind, path, source=source)
    if kind == "solidcraft":
        out = _run(info.cmd, "--version")
        m = re.search(r"(\d+\.\d+\.\d+(?:-[\w.]+)?)", out)
        info.version = m.group(1) if m else "?"
        info.gui = _gui_for(kind, path)
        return info
    if kind == "freecad":
        out = _run(info.cmd, "--version")
        m = re.search(r"FreeCAD\s+(\d+(?:\.\d+)+)", out)
        info.version = m.group(1) if m else "?"
        info.gui = _gui_for(kind, path)
        return info
    out = _run(info.cmd, "--version")
    m = re.search(r"version\s+(\d+(?:\.\d+)+\S*)", out, re.I) or re.search(r"(\d{4}\.\d{1,2}(?:\.\d+)*)", out)
    info.version = m.group(1) if m else (out.strip().splitlines() or ["?"])[-1][:40]
    helptext = _run(info.cmd, "--help")
    info.has_export_format = "--export-format" in helptext
    if "--backend" in helptext:
        info.manifold = True
        info.args.append("--backend=manifold")
    if kind == "pythonscad" and "--trust-python" in helptext:
        info.args.append("--trust-python")
    return info


def _normalize_configured(kind: str, configured: str) -> str:
    """Gewählte Programmoberfläche / .app auf die passende Konsolen-Datei abbilden."""
    p = Path(configured)
    if kind == "solidcraft":
        if IS_MAC and p.suffix == ".app" and p.is_dir():
            return str(p / "Contents" / "MacOS" / "solidcraft-cli")
        if p.stem.lower() == "solidcraft":       # Programmoberfläche gewählt → Kommandozeile daneben
            for n in ("solidcraft-cli.exe", "solidcraft-cli"):
                if (p.with_name(n)).exists():
                    return str(p.with_name(n))
        return configured
    if IS_MAC and p.suffix == ".app" and p.is_dir():
        if kind == "freecad":
            return str(p / "Contents" / "Resources" / "bin" / "freecadcmd")
        exes = [f for f in (p / "Contents" / "MacOS").glob("*") if "scad" in f.name.lower()]
        return str(exes[0]) if exes else configured
    if kind == "freecad" and p.name.lower() in ("freecad.exe", "freecad"):
        for n in ("freecadcmd.exe", "freecadcmd", "FreeCADCmd"):
            if (p.with_name(n)).exists():
                return str(p.with_name(n))
    return configured


def find_tool(kind: str, configured: str = "", portable: list[Path] | None = None) -> ToolInfo:
    if configured:
        configured = _normalize_configured(kind, configured)
        if os.path.isfile(configured):
            return probe(kind, _prefer_console(configured) if IS_WIN else configured, "eingestellt")
    for source, cands in (("installiert", _installed_candidates(kind)),
                          ("portabel", _portable_candidates(kind, portable or portable_dirs()))):
        infos = [probe(kind, c, source) for c in cands]
        infos = [i for i in infos if i.version not in ("", "?") or kind == "freecad"]
        if infos:
            infos.sort(key=lambda i: _version_key(i.version), reverse=True)
            return infos[0]
    return ToolInfo(kind)
