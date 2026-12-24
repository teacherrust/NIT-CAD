"""Updates für NIT-CAD: neue Version finden, laden und einspielen.

Wie NIT-CAD auf dem Rechner liegt, bestimmt die Art des Updates:
  "installer"  mit dem Installer eingerichtet (NIT-CAD.exe): Der neue Installer wird geladen (Prüfsumme wird
               kontrolliert) und still ausgeführt. Liegt NIT-CAD für alle Benutzer in C:\\Program Files, braucht
               das Administratorrechte – in Schulen übernimmt das meist die Schul-IT. Sie kann die Suche in den
               Vorgaben (config.json neben NIT-CAD.exe) mit "updates": "aus" abschalten.
  "verteilt"   von der Schul-IT verteilt (MSI, opsi oder Setup mit /VERTEILT=1; erkennbar an verteilung.txt neben
               NIT-CAD.exe): keine eigene Suche. Wer von Hand nachsieht, erfährt nur, dass es etwas Neues gibt.
  "quelltext"  entpacktes ZIP mit start.bat/start.sh: Die Dateien der neuen Version werden über die alten
               kopiert. Vorher kommt eine Sicherung des alten Stands in den Benutzerordner. Einstellungen,
               tools/ und die Python-Umgebung bleiben, wie sie sind; neue Python-Pakete richtet der Starter ein.
  "git"        mit git geholt: kein automatisches Update, weil eigene Änderungen verloren gehen könnten –
               nur ein Hinweis auf „git pull“.

Gesucht wird über die Seite github.com/…/releases/latest, nicht über die GitHub-API: Die erlaubt nur
60 Abfragen je Stunde und IP-Adresse, und eine ganze Schule teilt sich oft eine Adresse.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import zipfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

import requests
from PySide6.QtCore import QObject, Signal

from config import FROZEN, IS_WIN, ROOT
from version import REPO, VERSION
from sprache import t

SLUG = REPO.removeprefix("https://github.com/").strip("/")
UA = {"User-Agent": f"NIT-CAD/{VERSION} (Update-Suche)"}
# Ordner und Dateien im Projektordner, die ein Update nie anfasst
SKIP = {".git", ".venv", "tools", "config.json", "__pycache__"}
REQUIRED = ("app/main.py", "app/version.py")


class UpdateError(Exception):
    pass


# ------------------------------------------------------------------ Versionen

def parse_version(text: str) -> tuple[int, ...]:
    """'v1.2.0' → (1, 2). Nullen am Ende zählen nicht, damit 1.2 und 1.2.0 gleich sind."""
    m = re.match(r"\s*[vV]?(\d+(?:\.\d+)*)", text or "")
    if not m:
        return ()
    parts = [int(x) for x in m.group(1).split(".")]
    while len(parts) > 1 and parts[-1] == 0:
        parts.pop()
    return tuple(parts)


def is_newer(remote: str, local: str = VERSION) -> bool:
    r = parse_version(remote)
    return bool(r) and r > parse_version(local)


def install_kind(root: Path = ROOT) -> str:
    if FROZEN:
        return "verteilt" if (root / "verteilung.txt").exists() else "installer"
    if (root / ".git").exists():
        return "git"
    return "quelltext"


def setup_name(version: str) -> str:
    return f"NIT-CAD-Setup-{version}.exe"


@dataclass
class Update:
    tag: str           # z. B. "v1.2.0"
    kind: str          # "installer" | "verteilt" | "quelltext" | "git"

    @property
    def version(self) -> str:
        return self.tag.lstrip("vV")

    @property
    def page(self) -> str:
        return f"https://github.com/{SLUG}/releases/tag/{self.tag}"

    @property
    def url(self) -> str:
        if self.kind == "installer":
            return f"https://github.com/{SLUG}/releases/download/{self.tag}/{setup_name(self.version)}"
        return f"https://github.com/{SLUG}/archive/refs/tags/{self.tag}.zip"

    @property
    def sha_url(self) -> str:
        return self.url + ".sha256" if self.kind == "installer" else ""


# ------------------------------------------------------------------ Suchen

def latest_tag(timeout: float = 10) -> str | None:
    """Tag der neuesten veröffentlichten Version oder None (keine Verbindung, noch keine Version)."""
    try:
        r = requests.head(f"https://github.com/{SLUG}/releases/latest", allow_redirects=False,
                          timeout=timeout, headers=UA)
        m = re.search(r"/releases/tag/([^/?#]+)/?$", r.headers.get("Location", ""))
        if m:
            return unquote(m.group(1))
    except requests.RequestException:
        pass
    try:   # Ersatzweg über die API
        r = requests.get(f"https://api.github.com/repos/{SLUG}/releases/latest", timeout=timeout,
                         headers={**UA, "Accept": "application/vnd.github+json"})
        if r.ok:
            return r.json().get("tag_name") or None
    except (requests.RequestException, ValueError):
        pass
    return None


def find_update(local: str = VERSION, kind: str | None = None, timeout: float = 10) -> Update | None:
    """Neuere Version oder None. UpdateError, wenn GitHub nicht erreichbar ist."""
    kind = kind or install_kind()
    tag = latest_tag(timeout)
    if not tag:
        raise UpdateError(t("GitHub ist nicht erreichbar (Internetverbindung?).",
                            "GitHub cannot be reached (internet connection?)."))
    if not is_newer(tag, local):
        return None
    upd = Update(tag, kind)
    if kind == "installer":
        # Der Installer wird nach dem Veröffentlichen erst gebaut (gut 10 Minuten) – bis dahin nichts melden
        try:
            r = requests.head(upd.url, allow_redirects=True, timeout=timeout, headers=UA)
        except requests.RequestException:
            return None
        if r.status_code != 200:
            return None
    return upd


# ------------------------------------------------------------------ Laden

def _expected_sha(url: str, name: str) -> str:
    r = requests.get(url, timeout=20, headers=UA)
    r.raise_for_status()
    for line in r.text.splitlines():
        parts = line.split()
        if parts and (len(parts) == 1 or parts[-1].lstrip("*") == name):
            return parts[0].lower()
    return ""


def download(upd: Update, dest_dir: Path, progress=lambda pct, text: None, cancelled=lambda: False) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    name = setup_name(upd.version) if upd.kind == "installer" else f"NIT-CAD-{upd.version}.zip"
    target = dest_dir / name
    part = dest_dir / (name + ".part")
    h = hashlib.sha256()
    progress(0, t(f"Lade NIT-CAD {upd.version} …", f"Downloading NIT-CAD {upd.version} …"))
    try:
        with requests.get(upd.url, stream=True, timeout=60, headers=UA) as r:
            r.raise_for_status()
            total = int(r.headers.get("Content-Length") or 0)
            done = 0
            with part.open("wb") as fh:
                for chunk in r.iter_content(1 << 20):
                    if cancelled():
                        raise UpdateError(t("Abgebrochen.", "Cancelled."))
                    fh.write(chunk)
                    h.update(chunk)
                    done += len(chunk)
                    if total:
                        progress(int(done * 100 / total),
                                 t(f"Lade NIT-CAD {upd.version}: {done / 2**20:.0f} von {total / 2**20:.0f} MB",
                                   f"Downloading NIT-CAD {upd.version}: {done / 2**20:.0f} of {total / 2**20:.0f} "
                                   "MB"))
        if upd.sha_url:
            expected = _expected_sha(upd.sha_url, name)
            if not expected or expected != h.hexdigest():
                raise UpdateError(t("Die Prüfsumme stimmt nicht – die Datei ist beschädigt. Bitte später erneut versuchen.",
                                    "The checksum does not match – the file is damaged. Please try again later."))
    except requests.RequestException as exc:
        part.unlink(missing_ok=True)
        raise UpdateError(t(f"Laden fehlgeschlagen: {exc}", f"Download failed: {exc}")) from exc
    except BaseException:
        part.unlink(missing_ok=True)
        raise
    part.replace(target)
    progress(100, t(f"NIT-CAD {upd.version} ist geladen.", f"NIT-CAD {upd.version} has been downloaded."))
    return target


# ------------------------------------------------------------------ Einspielen

def apply_source(zip_path: Path, root: Path = ROOT, backup_dir: Path | None = None) -> int:
    """Kopiert die Dateien der neuen Version (ZIP von GitHub) über die alten. → Zahl der Dateien.

    Vorher kommt der alte Ordner app/ (und die Dateien im Hauptordner) nach backup_dir."""
    with tempfile.TemporaryDirectory(prefix="nitcad-update-") as tmp_name:
        tmp = Path(tmp_name)
        try:
            with zipfile.ZipFile(zip_path) as z:
                for m in z.infolist():
                    p = Path(m.filename)
                    if m.filename.startswith(("/", "\\")) or p.is_absolute() or ".." in p.parts:
                        raise UpdateError(t(f"Unsicherer Pfad im Archiv: {m.filename}",
                                            f"Unsafe path in the archive: {m.filename}"))
                z.extractall(tmp)
        except zipfile.BadZipFile as exc:
            raise UpdateError(t("Die geladene Datei ist kein gültiges ZIP-Archiv.",
                                "The downloaded file is not a valid ZIP archive.")) from exc
        tops = [d for d in tmp.iterdir() if d.is_dir()]
        src = tops[0] if len(tops) == 1 and not (tmp / "app").exists() else tmp
        if not all((src / r).is_file() for r in REQUIRED):
            raise UpdateError(t("Das Archiv enthält kein NIT-CAD.", "The archive does not contain NIT-CAD."))
        if backup_dir:
            shutil.rmtree(backup_dir, ignore_errors=True)
            shutil.copytree(root / "app", backup_dir / "app", ignore=shutil.ignore_patterns("__pycache__"))
            for f in src.iterdir():
                if f.is_file() and (root / f.name).is_file():
                    shutil.copyfile(root / f.name, backup_dir / f.name)
        count = 0
        for f in sorted(src.rglob("*")):
            rel = f.relative_to(src)
            if f.is_dir() or SKIP.intersection(rel.parts):
                continue
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, target)     # neue Änderungszeit → Python übersetzt die Module neu
            count += 1
        return count


def writable(folder: Path) -> bool:
    try:
        probe = folder / f".schreibtest-{os.getpid()}"
        probe.write_text("ok")
        probe.unlink()
        return True
    except OSError:
        return False


def for_all_users() -> bool:
    """Installiert für alle Benutzer (z. B. C:\\Program Files) – dann braucht ein Update Administratorrechte."""
    return FROZEN and not writable(ROOT)


def is_admin() -> bool:
    if not IS_WIN:
        return hasattr(os, "geteuid") and os.geteuid() == 0
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except (AttributeError, OSError):
        return False


def spawn_detached(cmd: list[str], console: bool = False) -> None:
    """Startet ein Programm, das weiterläuft, wenn NIT-CAD sich beendet."""
    if IS_WIN:
        flags = subprocess.CREATE_NEW_PROCESS_GROUP | (subprocess.CREATE_NEW_CONSOLE if console
                                                        else subprocess.DETACHED_PROCESS)
        subprocess.Popen(cmd, cwd=str(ROOT), creationflags=flags, close_fds=True)
    else:
        subprocess.Popen(cmd, cwd=str(ROOT), start_new_session=True, close_fds=True)


def run_installer(setup: Path, start_after: bool) -> None:
    """Installer still ausführen; er schließt NIT-CAD, ersetzt die Dateien und startet auf Wunsch neu."""
    args = [str(setup), "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS",
            "/ALLUSERS" if for_all_users() else "/CURRENTUSER"]
    if start_after:
        args.append("/NITCADSTART=1")
    spawn_detached(args)


def restart() -> None:
    """NIT-CAD neu starten – beim Quelltext über den Starter, der neue Python-Pakete einrichtet."""
    if FROZEN:
        spawn_detached([sys.executable])
    elif IS_WIN and (ROOT / "start.bat").exists():
        spawn_detached(["cmd.exe", "/c", str(ROOT / "start.bat")], console=True)
    elif (ROOT / "start.sh").exists():
        spawn_detached(["bash", str(ROOT / "start.sh")])
    else:
        spawn_detached([sys.executable, str(ROOT / "app" / "main.py")])


# ------------------------------------------------------------------ im Hintergrund

class Updater(QObject):
    """Suchen und Laden im Hintergrund. Signale kommen im Hauptthread an."""
    checked = Signal(object, bool, str)     # Update oder None, manuell gesucht?, Fehlermeldung
    progress = Signal(int, str)
    downloaded = Signal(object, str)        # Update, Pfad der Datei
    failed = Signal(str)

    def __init__(self, data_dir: Path, parent=None):
        super().__init__(parent)
        self.dir = data_dir / "update"
        self.kind = install_kind()
        self.busy = False
        self._cancel = False

    def cleanup(self):
        """Reste früherer Updates entfernen (der Installer ist längst gelaufen)."""
        shutil.rmtree(self.dir, ignore_errors=True)

    def check(self, manual: bool = False):
        def run():
            try:
                upd, err = find_update(kind=self.kind), ""
            except Exception as exc:     # Netz, Proxy … – beim automatischen Suchen still bleiben
                upd, err = None, str(exc) or exc.__class__.__name__
            self.checked.emit(upd, manual, err)
        threading.Thread(target=run, daemon=True).start()

    def fetch(self, upd: Update):
        if self.busy:
            return
        self.busy, self._cancel = True, False

        def run():
            try:
                path = download(upd, self.dir, self.progress.emit, lambda: self._cancel)
                self.downloaded.emit(upd, str(path))
            except Exception as exc:
                self.failed.emit(str(exc) or exc.__class__.__name__)
            finally:
                self.busy = False
        threading.Thread(target=run, daemon=True).start()

    def cancel(self):
        self._cancel = True
