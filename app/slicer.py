"""Slicer für den 3D-Druck finden und das Modell (STL) direkt darin öffnen.

Gesucht wird
  Windows: in der Liste der installierten Programme (Registry „Uninstall“) und an den üblichen Orten
           (C:\\Program Files, %LOCALAPPDATA%\\Programs)
  macOS:   in /Applications und ~/Applications
  Linux:   Befehle im PATH, Flatpak und AppImages (~/Applications, ~/AppImages, ~/Downloads)

Alle Slicer nehmen die STL-Datei als Argument an. Geprüft unter Windows 11 mit UltiMaker Cura 5.14,
Creality Print 7.3 und FlashPrint 5.
"""
from __future__ import annotations

import glob
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from sprache import t

IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"


@dataclass(frozen=True)
class Bekannt:
    key: str
    name: str
    muster: str                                     # Programmname (Registry, .app, AppImage), ohne Groß/klein
    exe: tuple[str, ...] = ()                       # Windows: Programmdatei(en)
    orte: tuple[str, ...] = ()                      # Windows: Suchmuster unter Program Files usw.
    befehle: tuple[str, ...] = ()                   # Linux/macOS: Befehle im PATH
    flatpak: str = ""                               # Linux: Flatpak-Kennung


# Reihenfolge = Vorrang, wenn mehrere gefunden werden und noch keiner gewählt ist
BEKANNT: tuple[Bekannt, ...] = (
    Bekannt("prusaslicer", "PrusaSlicer", r"\bprusa ?slicer\b", ("prusa-slicer.exe",),
            (r"Prusa3D\PrusaSlicer*\prusa-slicer.exe", r"PrusaSlicer*\prusa-slicer.exe"),
            ("prusa-slicer", "PrusaSlicer"), "com.prusa3d.PrusaSlicer"),
    Bekannt("cura", "UltiMaker Cura", r"\b(ulti ?maker )?cura\b", ("UltiMaker-Cura.exe", "Ultimaker-Cura.exe",
                                                                   "Cura.exe"),
            (r"UltiMaker Cura*\UltiMaker-Cura.exe", r"Ultimaker Cura*\Ultimaker-Cura.exe", r"Ultimaker Cura*\Cura.exe"),
            ("cura", "ultimaker-cura", "UltiMaker-Cura", "cura-slicer"), "com.ultimaker.cura"),
    Bekannt("bambustudio", "Bambu Studio", r"\bbambu ?studio\b", ("bambu-studio.exe",),
            (r"Bambu Studio*\bambu-studio.exe", r"BambuStudio*\bambu-studio.exe"),
            ("bambu-studio",), "com.bambulab.BambuStudio"),
    Bekannt("orcaslicer", "OrcaSlicer", r"\borca ?slicer\b", ("orca-slicer.exe",), (r"OrcaSlicer*\orca-slicer.exe",),
            ("orca-slicer",), "io.github.softfever.OrcaSlicer"),
    Bekannt("crealityprint", "Creality Print", r"\bcreality ?print\b", ("CrealityPrint.exe", "Creality Print.exe"),
            (r"Creality\Creality Print*\CrealityPrint.exe", r"Creality Print*\CrealityPrint.exe",
             r"Creality Print*\Creality Print.exe"), ("CrealityPrint", "crealityprint", "creality-print")),
    Bekannt("flashprint", "FlashPrint", r"\bflash ?print\b", ("FlashPrint.exe",),
            (r"FlashForge\FlashPrint*\FlashPrint.exe", r"FlashPrint*\FlashPrint.exe"),
            ("flashprint", "FlashPrint", "flashprint5")),
    Bekannt("orcaflashforge", "Orca-Flashforge", r"\borca.?flashforge\b", ("orca-flashforge.exe",),
            (r"Orca-Flashforge*\orca-flashforge.exe", r"FlashForge\Orca-Flashforge*\orca-flashforge.exe"),
            ("orca-flashforge",)),
    Bekannt("crealityslicer", "Creality Slicer", r"\bcreality ?slicer\b", ("Creality Slicer.exe", "CrealitySlicer.exe"),
            (r"Creality Slicer*\Creality Slicer.exe",)),
    Bekannt("anycubic", "Anycubic Slicer", r"\banycubic ?slicer", ("AnycubicSlicerNext.exe", "AnycubicSlicer.exe"),
            (r"AnycubicSlicer*\AnycubicSlicer*.exe",), ("AnycubicSlicerNext", "anycubicslicernext")),
    Bekannt("elegooslicer", "ElegooSlicer", r"\belegoo ?slicer\b", ("elegoo-slicer.exe", "ElegooSlicer.exe"),
            (r"ElegooSlicer*\elegoo-slicer.exe",), ("elegoo-slicer",)),
    Bekannt("qidistudio", "QIDI Studio", r"\bqidi ?studio\b", ("qidi-studio.exe", "QIDIStudio.exe"),
            (r"QIDIStudio*\qidi-studio.exe", r"QIDI Studio*\qidi-studio.exe"), ("qidi-studio",)),
    Bekannt("snapmakerorca", "Snapmaker Orca", r"\bsnapmaker ?orca\b", ("snapmaker-orca.exe", "Snapmaker_Orca.exe"),
            (r"Snapmaker Orca*\snapmaker-orca.exe",), ("snapmaker-orca",)),
    Bekannt("luban", "Snapmaker Luban", r"\bsnapmaker ?luban\b", ("Snapmaker Luban.exe",),
            (r"Snapmaker Luban*\Snapmaker Luban.exe",), ("snapmaker-luban",)),
    Bekannt("superslicer", "SuperSlicer", r"\bsuper ?slicer\b", ("superslicer.exe",), (r"SuperSlicer*\superslicer.exe",),
            ("superslicer",)),
    Bekannt("ideamaker", "ideaMaker", r"\bideamaker\b", ("ideaMaker.exe",),
            (r"Raise3D\ideaMaker*\ideaMaker.exe", r"ideaMaker*\ideaMaker.exe"), ("ideamaker",)),
    Bekannt("simplify3d", "Simplify3D", r"\bsimplify ?3d\b", ("Simplify3D.exe",), (r"Simplify3D*\Simplify3D.exe",),
            ("Simplify3D",)),
    Bekannt("mattercontrol", "MatterControl", r"\bmatter ?control\b", ("MatterControl.exe",),
            (r"MatterHackers\MatterControl*\MatterControl.exe",), ("mattercontrol",)),
    Bekannt("chitubox", "CHITUBOX", r"\bchitubox\b", ("CHITUBOX.exe", "CHITUBOX Basic.exe"),
            (r"CHITUBOX*\CHITUBOX*.exe",), ("chitubox",)),
    Bekannt("lychee", "Lychee Slicer", r"\blychee\b", ("Lychee.exe", "LycheeSlicer.exe"),
            (r"Lychee*\Lychee*.exe", r"Mango3D\Lychee*\Lychee*.exe"), ("lychee", "lycheeslicer")),
)
BY_KEY = {b.key: b for b in BEKANNT}
APPIMAGE_ORTE = ("~/Applications", "~/AppImages", "~/Downloads", "~/.local/bin", "/opt")
SYSTEM = "system"          # cfg["slicer"]: Standardprogramm für STL-Dateien
EIGENES = "eigenes"        # cfg["slicer"]: selbst gewähltes Programm (cfg["slicer_path"])


@dataclass
class Slicer:
    key: str
    name: str
    pfad: str                      # Programmdatei, .app-Ordner (macOS) oder Flatpak-Kennung
    art: str = "exe"               # exe | app | flatpak
    version: str = ""
    quelle: str = ""               # wo gefunden (für die Anzeige im Tooltip)

    def befehl(self, datei: str | Path) -> list[str]:
        datei = str(datei)
        if self.art == "app":
            return ["open", "-a", self.pfad, datei]
        if self.art == "flatpak":
            return ["flatpak", "run", "--file-forwarding", self.pfad, "@@", datei, "@@"]
        return [self.pfad, datei]


def _version_key(v: str) -> tuple:
    return tuple(int(n) for n in re.findall(r"\d+", v)[:4]) or (0,)


def _bekannt_fuer(name: str) -> Bekannt | None:
    """Welcher Slicer steckt hinter einem Programmnamen? (genauere Muster zuerst: „Orca-Flashforge“ vor
    „OrcaSlicer“)"""
    treffer = [b for b in BEKANNT if re.search(b.muster, name, re.I)]
    if not treffer:
        return None
    return max(treffer, key=lambda b: len(b.muster))


# ---------------------------------------------------------------------- Windows

def _registry_eintraege() -> list[dict]:
    """Alle installierten Programme: DisplayName, DisplayVersion, DisplayIcon, InstallLocation, UninstallString."""
    import winreg
    werte = ("DisplayName", "DisplayVersion", "DisplayIcon", "InstallLocation", "UninstallString")
    eintraege = []
    for wurzel in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for sicht in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            try:
                k = winreg.OpenKey(wurzel, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall", 0,
                                   winreg.KEY_READ | sicht)
            except OSError:
                continue
            with k:
                for i in range(winreg.QueryInfoKey(k)[0]):
                    try:
                        with winreg.OpenKey(k, winreg.EnumKey(k, i)) as sk:
                            e = {}
                            for w in werte:
                                try:
                                    e[w] = str(winreg.QueryValueEx(sk, w)[0])
                                except OSError:
                                    pass
                    except OSError:
                        continue
                    if e.get("DisplayName"):
                        eintraege.append(e)
    return eintraege


def _pfad_aus(text: str) -> str:
    """'"C:\\x\\a.exe",0' → C:\\x\\a.exe"""
    text = (text or "").strip()
    if text.startswith('"'):
        return text[1:].split('"', 1)[0]
    return re.sub(r",\s*-?\d+$", "", text).strip()


def _exe_aus_eintrag(b: Bekannt, e: dict) -> str:
    namen = {n.lower() for n in b.exe}
    icon = _pfad_aus(e.get("DisplayIcon", ""))
    if icon.lower().endswith(".exe") and Path(icon).name.lower() in namen and os.path.isfile(icon):
        return icon
    ordner = [e.get("InstallLocation", "").strip().strip('"')]
    for p in (icon, _pfad_aus(e.get("UninstallString", ""))):
        if p:
            ordner.append(str(Path(p).parent))
    for o in ordner:
        if o and os.path.isdir(o):
            for n in b.exe:
                if os.path.isfile(os.path.join(o, n)):
                    return os.path.join(o, n)
    return ""


def _windows_basen() -> list[str]:
    env = os.environ
    basen = [env.get("ProgramFiles", r"C:\Program Files"), env.get("ProgramW6432", ""),
             env.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
             os.path.join(env.get("LOCALAPPDATA", ""), "Programs") if env.get("LOCALAPPDATA") else ""]
    return [b for b in dict.fromkeys(basen) if b]


def _finde_windows() -> list[Slicer]:
    gefunden: list[Slicer] = []
    try:
        eintraege = _registry_eintraege()
    except Exception:          # ohne Registry (z. B. eingeschränktes Konto): nur die Ordner durchsuchen
        eintraege = []
    for e in eintraege:
        b = _bekannt_fuer(e["DisplayName"])
        if b and (exe := _exe_aus_eintrag(b, e)):
            gefunden.append(Slicer(b.key, b.name, exe, "exe", e.get("DisplayVersion") or e["DisplayName"],
                                   "installiert"))
    for basis in _windows_basen():
        for b in BEKANNT:
            for muster in b.orte:
                for exe in glob.glob(os.path.join(basis, *muster.split("\\"))):
                    # Version aus dem Ordnernamen („UltiMaker Cura 5.14.0“), nicht aus dem ganzen Pfad
                    gefunden.append(Slicer(b.key, b.name, exe, "exe", Path(exe).parent.name, "Programmordner"))
    return gefunden


# ---------------------------------------------------------------------- macOS und Linux

def _finde_mac() -> list[Slicer]:
    gefunden = []
    for basis in ("/Applications", os.path.expanduser("~/Applications")):
        for app in glob.glob(os.path.join(basis, "*.app")) + glob.glob(os.path.join(basis, "*", "*.app")):
            name = Path(app).stem
            if b := _bekannt_fuer(name):
                gefunden.append(Slicer(b.key, b.name, app, "app", name, "Programme"))
    return gefunden


def _flatpak_installiert(kennung: str) -> bool:
    return any(os.path.isdir(os.path.join(d, kennung)) for d in
               ("/var/lib/flatpak/app", os.path.expanduser("~/.local/share/flatpak/app")))


def _finde_linux() -> list[Slicer]:
    gefunden = []
    for b in BEKANNT:
        for cmd in b.befehle:
            if w := shutil.which(cmd):
                gefunden.append(Slicer(b.key, b.name, w, "exe", "", "Befehl"))
        if b.flatpak and shutil.which("flatpak") and _flatpak_installiert(b.flatpak):
            gefunden.append(Slicer(b.key, b.name, b.flatpak, "flatpak", "", "Flatpak"))
    for d in APPIMAGE_ORTE:
        for img in glob.glob(os.path.join(os.path.expanduser(d), "*.[Aa]pp[Ii]mage")):
            b = _bekannt_fuer(Path(img).name)
            if b and os.access(img, os.X_OK):
                gefunden.append(Slicer(b.key, b.name, img, "exe", Path(img).name, "AppImage"))
    return gefunden


# ---------------------------------------------------------------------- öffentlich

def finde() -> list[Slicer]:
    """Alle gefundenen Slicer, je Programm nur die neueste Version, in der Reihenfolge von BEKANNT."""
    if IS_WIN:
        roh = _finde_windows()
    elif IS_MAC:
        roh = _finde_mac()
    else:
        roh = _finde_linux()
    beste: dict[str, Slicer] = {}
    for s in roh:
        alt = beste.get(s.key)
        if alt is None or _version_key(s.version) > _version_key(alt.version):
            beste[s.key] = s
    reihenfolge = [b.key for b in BEKANNT]
    return sorted(beste.values(), key=lambda s: reihenfolge.index(s.key))


def eigener(pfad: str) -> Slicer | None:
    """Ein selbst gewähltes Programm (Einstellung slicer_path)."""
    pfad = (pfad or "").strip()
    if not pfad or not os.path.exists(pfad):
        return None
    p = Path(pfad)
    b = _bekannt_fuer(p.stem)
    name = b.name if b else p.stem
    art = "app" if IS_MAC and p.suffix.lower() == ".app" else "exe"
    return Slicer(EIGENES, name, pfad, art, "", t("selbst gewählt", "chosen by you"))


def standard(gefunden: list[Slicer], wahl: str, eigener_pfad: str = "") -> Slicer | None:
    """Der Slicer für den Knopf: gewählt (cfg["slicer"]), sonst der erste gefundene. None = Standardprogramm."""
    if wahl == SYSTEM:
        return None
    if wahl == EIGENES:
        if s := eigener(eigener_pfad):
            return s
    for s in gefunden:
        if s.key == wahl:
            return s
    return gefunden[0] if gefunden else None


def oeffne(s: Slicer, datei: str | Path) -> subprocess.Popen:
    """Slicer mit der Datei starten, unabhängig von NIT-CAD (läuft weiter, wenn NIT-CAD geschlossen wird)."""
    cmd = s.befehl(datei)
    if IS_WIN:
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        return subprocess.Popen(cmd, cwd=str(Path(s.pfad).parent), creationflags=flags, close_fds=True,
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    cwd = str(Path(s.pfad).parent) if s.art == "exe" else None
    return subprocess.Popen(cmd, cwd=cwd, start_new_session=True, close_fds=True,
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
