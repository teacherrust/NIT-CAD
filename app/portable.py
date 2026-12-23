"""Portable Versionen der CAD-Programme herunterladen – ohne Installation und ohne Administratorrechte.

Quelle sind die offiziellen Veröffentlichungen der Projekte auf GitHub:
  OpenSCAD   github.com/openscad/openscad      (Windows .zip, Linux .AppImage, macOS .dmg)
  PythonSCAD github.com/pythonscad/pythonscad  (Windows .zip, Linux .AppImage, macOS .dmg)
  FreeCAD    github.com/FreeCAD/FreeCAD        (Windows .7z,  Linux .AppImage, macOS .dmg)
  SolidCraft github.com/tangency-labs/solidcraft (Windows .zip, Linux .tar.gz, macOS .dmg)
Ziel: tools/<programm>/<version>/ neben start.bat (oder im Benutzerordner, falls schreibgeschützt).
"""
from __future__ import annotations

import hashlib
import os
import platform
import queue
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import threading
import zipfile
from pathlib import Path

import requests
from PySide6.QtCore import QObject, Signal

from config import FROZEN, IS_MAC, IS_WIN, NO_WINDOW, TOOL_NAMES, portable_dirs
from version import VERSION
from sprache import t

REPOS = {"openscad": "openscad/openscad", "pythonscad": "pythonscad/pythonscad", "freecad": "FreeCAD/FreeCAD",
         "solidcraft": "tangency-labs/solidcraft"}
PAGES = {"openscad": "https://openscad.org/downloads.html",
         "pythonscad": "https://pythonscad.org",
         "freecad": "https://www.freecad.org/downloads.php",
         "solidcraft": "https://solidcraft.io/download"}
RELEASE_PAGES = {k: f"https://github.com/{r}/releases" for k, r in REPOS.items()}
# OpenSCAD: die letzte „fertige“ Version ist von 2021 (ohne den schnellen Manifold-Rechenkern);
# deshalb auch Release-Kandidaten zulassen. FreeCAD-Wochenversionen nicht.
ALLOW_PRERELEASE = {"openscad": True, "pythonscad": False, "freecad": False, "solidcraft": False}
UA = {"User-Agent": f"NIT-CAD/{VERSION}", "Accept": "application/vnd.github+json"}


def platform_key() -> str:
    arm = platform.machine().lower() in ("arm64", "aarch64")
    if IS_WIN:
        return "win-arm64" if arm else "win-x64"
    if IS_MAC:
        return "mac-arm64" if arm else "mac-x64"
    return "linux-arm64" if arm else "linux-x64"


def _mac_major() -> int:
    try:
        return int(platform.mac_ver()[0].split(".")[0])
    except (ValueError, IndexError):
        return 0


def asset_pattern(kind: str, pk: str | None = None) -> str | None:
    pk = pk or platform_key()
    if kind == "openscad":
        return {"win-x64": r"^OpenSCAD-[\w.-]+-x86-64\.zip$",
                "linux-x64": r"^OpenSCAD-[\w.-]+-x86_64\.AppImage$",
                "mac-arm64": r"^OpenSCAD-[\w.-]+\.dmg$", "mac-x64": r"^OpenSCAD-[\w.-]+\.dmg$"}.get(pk)
    if kind == "pythonscad":
        return {"win-x64": r"^PythonSCAD-[\w.-]+-windows-x86-64\.zip$",
                "linux-x64": r"^PythonSCAD-[\w.-]+-x86_64\.AppImage$",
                "mac-arm64": r"^PythonSCAD-[\w.-]+\.dmg$", "mac-x64": r"^PythonSCAD-[\w.-]+\.dmg$"}.get(pk)
    if kind == "freecad":
        mac_arm = r"^FreeCAD_[\w.-]+-macOS15-arm64\.dmg$" if _mac_major() >= 15 else r"^FreeCAD_[\w.-]+-macOS11-arm64\.dmg$"
        return {"win-x64": r"^FreeCAD_[\w.-]+-Windows-x86_64\.7z$",
                "win-arm64": r"^FreeCAD_[\w.-]+-Windows-arm64[\w-]*\.7z$",
                "linux-x64": r"^FreeCAD_[\w.-]+-Linux-x86_64\.AppImage$",
                "linux-arm64": r"^FreeCAD_[\w.-]+-Linux-aarch64\.AppImage$",
                "mac-arm64": mac_arm, "mac-x64": r"^FreeCAD_[\w.-]+-macOS10-x86_64\.dmg$"}.get(pk)
    if kind == "solidcraft":
        # Windows: portable zip (solidcraft.exe + solidcraft-cli.exe); Linux: tar.gz (bin/solidcraft-cli)
        return {"win-x64": r"^solidcraft-\d[\w.]*-windows-x64-portable\.zip$",
                "win-arm64": r"^solidcraft-\d[\w.]*-windows-arm64-portable\.zip$",
                "linux-x64": r"^solidcraft-\d[\w.]*-linux-x86_64\.tar\.gz$",
                "linux-arm64": r"^solidcraft-\d[\w.]*-linux-aarch64\.tar\.gz$",
                "mac-arm64": r"^solidcraft-\d[\w.]*-macos-aarch64\.dmg$",
                "mac-x64": r"^solidcraft-\d[\w.]*-macos-x86_64\.dmg$"}.get(pk)
    return None


def approx_size_mb(kind: str) -> int:
    pk = platform_key()
    return {"openscad": 80, "pythonscad": 110 if pk.startswith("win") else 150,
            "freecad": 360 if pk.startswith("win") else (620 if pk.startswith("mac") else 770),
            "solidcraft": 190 if not pk.startswith("mac") else 140}[kind]


def target_base(data_dir: Path | None) -> Path:
    """Erster beschreibbarer Ablageort für portable Programme."""
    for d in portable_dirs(data_dir):
        try:
            d.mkdir(parents=True, exist_ok=True)
            probe = d / ".schreibtest"
            probe.write_text("ok")
            probe.unlink()
            return d
        except OSError:
            continue
    raise OSError(t("Kein beschreibbarer Ordner für portable Programme gefunden.",
                    "No writable folder for portable programs found."))


class PortableError(Exception):
    pass


def find_release(kind: str) -> dict:
    """{'tag', 'name', 'url', 'size', 'sha256'} der neuesten passenden Datei."""
    pat = asset_pattern(kind)
    if not pat:
        raise PortableError(t(f"Für dieses Betriebssystem ({platform_key()}) gibt es keine portable "
                              f"{TOOL_NAMES[kind]}-Version.",
                              f"There is no portable {TOOL_NAMES[kind]} version for this operating system "
                              f"({platform_key()})."))
    def get(url: str, **params):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=20)
        except requests.RequestException as exc:
            raise PortableError(t(f"Keine Verbindung zu GitHub: {exc}", f"No connection to GitHub: {exc}")) from exc
        if r.status_code == 403:
            raise PortableError(t("GitHub lässt gerade keine weiteren Abfragen zu (Limit pro Stunde, z. B. wenn viele "
                                  "Rechner der Schule gleichzeitig laden). Bitte später erneut versuchen.",
                                  "GitHub is not accepting any more requests at the moment (hourly limit, e.g. "
                                  "when many computers at the school download at the same time). Please try again "
                                  "later."))
        return r

    api = f"https://api.github.com/repos/{REPOS[kind]}/releases"
    releases = []
    if not ALLOW_PRERELEASE[kind]:
        r = get(api + "/latest")
        if r.status_code == 200:
            releases.append(r.json())
    if not any(re.match(pat, a["name"]) for rel in releases for a in rel.get("assets") or []):
        r = get(api, per_page=30)
        r.raise_for_status()
        releases = r.json()
    for rel in releases:
        if rel.get("draft") or (rel.get("prerelease") and not ALLOW_PRERELEASE[kind]):
            continue
        if re.search(r"weekly|nightly|snapshot", rel.get("tag_name", ""), re.I):
            continue
        assets = rel.get("assets") or []
        for a in assets:
            if re.match(pat, a["name"]):
                sha = (a.get("digest") or "").removeprefix("sha256:")
                side = next((b for b in assets if b["name"] in (a["name"] + ".sha256", "SHA256SUMS.txt",
                                                                 "SHA256SUMS")), None)
                return {"tag": rel["tag_name"], "name": a["name"], "url": a["browser_download_url"],
                        "size": int(a.get("size") or 0), "sha256": sha,
                        "sha256_url": side["browser_download_url"] if side and not sha else ""}
    raise PortableError(t(f"Keine passende {TOOL_NAMES[kind]}-Datei für {platform_key()} gefunden.",
                          f"No matching {TOOL_NAMES[kind]} file found for {platform_key()}."))


# ------------------------------------------------------------------ Entpacken

def _extract_7z(archive: Path, dest: Path, log):
    if IS_WIN:
        tar = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "tar.exe"
        if tar.exists():
            r = subprocess.run([str(tar), "-xf", str(archive), "-C", str(dest)], capture_output=True,
                               creationflags=NO_WINDOW)
            if r.returncode == 0:
                return
            log(t("Windows-tar konnte das Archiv nicht entpacken – versuche py7zr …",
                  "Windows tar could not unpack the archive – trying py7zr …"))
    try:
        import py7zr  # noqa: F401
    except ImportError:
        if FROZEN:      # installierte Version: py7zr gehört dazu; fehlt es, lässt es sich nicht nachladen
            raise PortableError(t("Das Archiv lässt sich nicht entpacken. Bitte FreeCAD von der Webseite installieren.",
                                  "The archive cannot be unpacked. Please install FreeCAD from its website."))
        log(t("Installiere das Entpack-Modul py7zr …", "Installing the unpacking module py7zr …"))
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "py7zr"], check=True,
                       creationflags=NO_WINDOW)
    import py7zr
    with py7zr.SevenZipFile(archive) as z:
        z.extractall(dest)


def _extract_appimage(kind: str, image: Path, dest: Path):
    image.chmod(image.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    r = subprocess.run([str(image), "--appimage-extract"], cwd=dest, capture_output=True)
    root = dest / "squashfs-root"
    if r.returncode != 0 or not root.exists():
        raise PortableError(t("AppImage konnte nicht entpackt werden: ",
                              "The AppImage could not be unpacked: ") + r.stderr.decode(errors="replace")[-300:])
    if kind == "freecad":
        # eigene Startdateien: Konsole (für NIT-CAD) und Oberfläche
        cmd = dest / "freecadcmd-werkbank"
        cmd.write_text('#!/bin/sh\nHERE="$(dirname "$(readlink -f "$0")")/squashfs-root"\n'
                       'export LD_LIBRARY_PATH="$HERE/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"\n'
                       'if [ -x "$HERE/usr/bin/freecadcmd" ]; then exec "$HERE/usr/bin/freecadcmd" "$@"; fi\n'
                       'exec "$HERE/AppRun" -c "$@"\n')
        gui = dest / "freecad-werkbank"
        gui.write_text('#!/bin/sh\nexec "$(dirname "$(readlink -f "$0")")/squashfs-root/AppRun" "$@"\n')
        for f in (cmd, gui):
            f.chmod(0o755)


def _extract_dmg(image: Path, dest: Path):
    mnt = Path(tempfile.mkdtemp(prefix="cadwb-dmg-"))
    r = subprocess.run(["hdiutil", "attach", "-nobrowse", "-readonly", "-noautoopen", "-mountpoint", str(mnt),
                        str(image)], input=b"Y\n", capture_output=True)
    if r.returncode != 0:
        raise PortableError(t("Disk-Image konnte nicht geöffnet werden: ",
                              "The disk image could not be opened: ") + r.stderr.decode(errors="replace")[-300:])
    try:
        apps = list(mnt.glob("*.app"))
        if not apps:
            raise PortableError(t("Im Disk-Image wurde kein Programm (.app) gefunden.",
                                  "No program (.app) was found in the disk image."))
        for app in apps:
            subprocess.run(["ditto", str(app), str(dest / app.name)], check=True)
    finally:
        subprocess.run(["hdiutil", "detach", str(mnt), "-quiet"], capture_output=True)
        shutil.rmtree(mnt, ignore_errors=True)


def _expected_sha(url: str, name: str) -> str:
    """Prüfsumme aus einer .sha256-Datei oder einer Sammeldatei (SHA256SUMS.txt)."""
    try:
        text = requests.get(url, timeout=20, headers={"User-Agent": UA["User-Agent"]}).text
    except requests.RequestException:
        return ""
    lines = [l.split() for l in text.splitlines() if l.strip()]
    for parts in lines:
        if len(parts) >= 2 and parts[-1].lstrip("*") == name:
            return parts[0]
    return lines[0][0] if len(lines) == 1 and lines[0] else ""


def _extract_tar(archive: Path, dest: Path):
    with tarfile.open(archive) as tar:
        if hasattr(tarfile, "data_filter"):      # Python ≥ 3.12 (und neuere 3.10/3.11): sicheres Entpacken
            tar.extractall(dest, filter="data")
        else:
            for m in tar.getmembers():
                if m.name.startswith(("/", "..")) or ".." in Path(m.name).parts:
                    raise PortableError(t(f"Unsicherer Pfad im Archiv: {m.name}",
                                          f"Unsafe path in the archive: {m.name}"))
            tar.extractall(dest)


def install(kind: str, data_dir: Path | None, progress, cancelled) -> Path:
    """Lädt und entpackt. progress(prozent, text); cancelled() → True bricht ab. Gibt den Zielordner zurück."""
    progress(0, t("Suche die neueste Version …", "Looking for the latest version …"))
    rel = find_release(kind)
    base = target_base(data_dir) / kind
    base.mkdir(parents=True, exist_ok=True)
    need = rel["size"] * 4          # Archiv + entpackt (gut komprimierte Programme werden 3-mal so groß)
    free = shutil.disk_usage(base).free
    if need and free < need:
        raise PortableError(t(f"Zu wenig Speicherplatz: nötig ca. {need // 2**20} MB, frei {free // 2**20} MB.",
                              f"Not enough disk space: approx. {need // 2**20} MB needed, {free // 2**20} MB free."))
    dl_dir = base / "_download"
    dl_dir.mkdir(exist_ok=True)
    part = dl_dir / (rel["name"] + ".part")
    mb = rel["size"] / 2**20
    progress(0, t(f"Lade {rel['name']} ({mb:.0f} MB) …", f"Downloading {rel['name']} ({mb:.0f} MB) …"))
    h = hashlib.sha256()
    with requests.get(rel["url"], stream=True, timeout=60, headers={"User-Agent": UA["User-Agent"]}) as r:
        r.raise_for_status()
        total = int(r.headers.get("Content-Length") or rel["size"] or 0)
        done = 0
        with part.open("wb") as fh:
            for chunk in r.iter_content(1 << 20):
                if cancelled():
                    raise PortableError(t("Abgebrochen.", "Cancelled."))
                fh.write(chunk)
                h.update(chunk)
                done += len(chunk)
                if total:
                    progress(int(done * 90 / total), t(f"Lade {rel['name']}: {done / 2**20:.0f} von {total / 2**20:.0f} MB",
                                                       f"Downloading {rel['name']}: {done / 2**20:.0f} of "
                                                       f"{total / 2**20:.0f} MB"))
    expected = rel["sha256"]
    if not expected and rel["sha256_url"]:
        expected = _expected_sha(rel["sha256_url"], rel["name"])
    if expected and expected.lower() != h.hexdigest():
        part.unlink(missing_ok=True)
        raise PortableError(t("Die Prüfsumme stimmt nicht – die Datei ist beschädigt. Bitte erneut versuchen.",
                              "The checksum does not match – the file is damaged. Please try again."))
    archive = dl_dir / rel["name"]
    if archive.exists():
        archive.unlink()
    part.rename(archive)

    folder = re.sub(r"\.(zip|7z|AppImage|dmg|tar\.gz)$", "", rel["name"])
    dest = base / folder
    if dest.exists():
        shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    progress(92, t("Entpacke … (das kann einige Minuten dauern)", "Unpacking … (this can take a few minutes)"))
    try:
        if rel["name"].endswith(".zip"):
            with zipfile.ZipFile(archive) as z:
                z.extractall(dest)
        elif rel["name"].endswith(".7z"):
            _extract_7z(archive, dest, lambda t: progress(93, t))
        elif rel["name"].endswith(".tar.gz"):
            _extract_tar(archive, dest)
        elif rel["name"].endswith(".AppImage"):
            _extract_appimage(kind, archive, dest)
        elif rel["name"].endswith(".dmg"):
            _extract_dmg(archive, dest)
    except Exception:
        shutil.rmtree(dest, ignore_errors=True)
        raise
    finally:
        shutil.rmtree(dl_dir, ignore_errors=True)
    # ältere portable Versionen desselben Programms entfernen
    for old in base.iterdir():
        if old.is_dir() and old != dest:
            shutil.rmtree(old, ignore_errors=True)
    progress(100, t(f"{TOOL_NAMES[kind]} {rel['tag']} ist bereit.", f"{TOOL_NAMES[kind]} {rel['tag']} is ready."))
    return dest


class PortableInstaller(QObject):
    """Lädt nacheinander im Hintergrund. Signale kommen im Hauptthread an."""
    progress = Signal(str, int, str)      # programm, prozent, text
    finished = Signal(str, bool, str)     # programm, ok, meldung

    def __init__(self, data_dir: Path, parent=None):
        super().__init__(parent)
        self.data_dir = data_dir
        self._queue: queue.Queue = queue.Queue()
        self._active: set[str] = set()
        self._cancel: set[str] = set()
        self._thread: threading.Thread | None = None

    def is_busy(self, kind: str | None = None) -> bool:
        return bool(self._active) if kind is None else kind in self._active

    def enqueue(self, kind: str):
        if kind in self._active:
            return
        self._active.add(kind)
        self._cancel.discard(kind)
        self._queue.put(kind)
        self.progress.emit(kind, 0, t("Wartet …", "Waiting …"))
        if not (self._thread and self._thread.is_alive()):
            self._thread = threading.Thread(target=self._work, daemon=True)
            self._thread.start()

    def cancel(self, kind: str):
        self._cancel.add(kind)

    def _work(self):
        while True:
            try:
                kind = self._queue.get(timeout=1)
            except queue.Empty:
                return
            try:
                dest = install(kind, self.data_dir,
                               lambda p, t, k=kind: self.progress.emit(k, p, t),
                               lambda k=kind: k in self._cancel)
                ok, msg = True, t(f"{TOOL_NAMES[kind]} wurde nach {dest} geladen.",
                                  f"{TOOL_NAMES[kind]} was downloaded to {dest}.")
            except Exception as exc:     # Netz, Speicher, Entpacken …
                ok, msg = False, str(exc) or exc.__class__.__name__
            self._active.discard(kind)
            self.finished.emit(kind, ok, msg)
