"""Versionsverlauf: jede erfolgreich berechnete Fassung wird mit Vorschaubild gespeichert."""
from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from sprache import KURZ_ZEIT, herkunft, kuerzel


@dataclass
class Version:
    nr: int
    time: float
    source: str
    lang: str
    file: str
    thumb: str = ""
    size: list = field(default_factory=list)
    volume: float = 0.0

    @property
    def label(self) -> str:
        zeit = time.strftime(KURZ_ZEIT[kuerzel()], time.localtime(self.time))
        dims = " × ".join(f"{v:.0f}" for v in self.size) + " mm" if self.size else ""
        return f"v{self.nr}  ·  {zeit}  ·  {herkunft(self.source)}\n{MODE_NAMES.get(self.lang, self.lang)}   {dims}"


MODE_NAMES = {"python": "PythonSCAD", "freecad": "FreeCAD", "onshape": "Onshape", "solidcraft": "SolidCraft",
              "scad": "OpenSCAD"}              # ohne Reiter seit 1.5.0, steht aber noch in älteren Verläufen
EXT = {"python": ".py", "freecad": ".py", "onshape": ".fs", "solidcraft": ".json"}


class History:
    def __init__(self, folder: Path):
        self.dir = folder
        self.dir.mkdir(parents=True, exist_ok=True)
        self.index = self.dir / "verlauf.json"
        self.versions: list[Version] = []
        if self.index.exists():
            try:
                self.versions = [Version(**d) for d in json.loads(self.index.read_text(encoding="utf-8"))]
            except Exception:
                self.versions = []

    def _save(self):
        self.index.write_text(json.dumps([asdict(v) for v in self.versions], indent=1), encoding="utf-8")

    def code_of(self, v: Version) -> str:
        try:
            return (self.dir / v.file).read_text(encoding="utf-8")
        except OSError:
            return ""

    def last(self, lang: str | None = None) -> Version | None:
        for v in reversed(self.versions):
            if lang is None or v.lang == lang:
                return v
        return None

    def add(self, code: str, lang: str, source: str, size=None, volume=0.0) -> tuple[Version, bool]:
        """Legt eine Version an. Rückgabe (version, neu_angelegt).

        Gleicher Code wie zuletzt (im selben Werkzeug) → keine neue Version. Mehrere
        Parameter-Änderungen direkt hintereinander werden zu einer Version zusammengefasst.
        """
        last = self.last(lang)
        if last and self.code_of(last) == code:
            return last, False
        if last and last is self.last() and source == "Parameter" and last.source == "Parameter":
            (self.dir / last.file).write_text(code, encoding="utf-8")
            last.time = time.time()
            last.size = list(size or [])
            last.volume = volume
            self._save()
            return last, False
        newest = self.last()
        nr = (newest.nr + 1) if newest else 1
        ext = EXT.get(lang, ".scad")
        stamp = time.strftime("%Y%m%d-%H%M%S")
        v = Version(nr, time.time(), source, lang, f"v{nr:04d}_{stamp}{ext}",
                    size=list(size or []), volume=volume)
        (self.dir / v.file).write_text(code, encoding="utf-8")
        self.versions.append(v)
        self._save()
        return v, True

    def set_thumb(self, v: Version, png: bytes):
        name = Path(v.file).with_suffix(".png").name
        (self.dir / name).write_bytes(png)
        v.thumb = name
        self._save()

    def thumb_path(self, v: Version) -> Path | None:
        return (self.dir / v.thumb) if v.thumb else None
