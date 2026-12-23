"""Gemeinsames für das Hauptfenster und seine Teile: Name, Symbol, Beispiele, kleine Hilfsfunktionen."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
from PySide6.QtGui import QFont, QIcon, QPainter, QPixmap, QTextDocument

from config import APP_DIR, IS_MAC, IS_WIN
from renderer import RenderResult

APP = "NIT-CAD"
ICON = APP_DIR / "icons" / "nitcad_256.png"

# Beispiele aus der Anleitung (nitcad:beispiel/<name>): Name → (Reiter, Datei in app/beispiele)
BEISPIELE = {"freecad": ("freecad", "chip_freecad.py"), "solidcraft": ("solidcraft", "chip_solidcraft.json"),
             "python": ("python", "chip_pythonscad.py"),
             "onshape": ("onshape", "chip_onshape.fs"), "balken": ("freecad", "balken_freecad.py"),
             "stimmgabel": ("freecad", "stimmgabel_freecad.py"),
             "kuehlkoerper": ("freecad", "kuehlkoerper_freecad.py"),
             # Musterlösungen der Aufgabensammlung (anleitung/aufgaben.html)
             "namensschild": ("python", "aufgabe1_namensschild_pythonscad.py"),
             "untersetzer": ("python", "aufgabe2_untersetzer_pythonscad.py"),
             "stiftehalter": ("freecad", "aufgabe3_stiftehalter_freecad.py"),
             "handystaender": ("python", "aufgabe4_handystaender_pythonscad.py"),
             "bohrerstaender": ("python", "aufgabe5_bohrerstaender_pythonscad.py"),
             "winkel": ("freecad", "aufgabe6_winkel_freecad.py"),
             "regalwinkel": ("freecad", "aufgabe7_regalwinkel_freecad.py"),
             "box": ("python", "aufgabe8_box_pythonscad.py"),
             "waben": ("python", "aufgabe9_waben_pythonscad.py")}

PY_MODES = ("python", "freecad")          # Reiter, in denen Code echtes Python ist
TRUSTED_SOURCES = ("Editor", "Beispiel", "Verlauf")   # danach darf in PY_MODES automatisch gerechnet werden


def png_bytes(img, max_w=None, max_h=None) -> bytes:
    if max_w and max_h:
        img = img.scaled(max_w, max_h, Qt.AspectRatioMode.KeepAspectRatio,
                         Qt.TransformationMode.SmoothTransformation)
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    return bytes(ba.data())


def emoji_icon(ch: str, size: int = 52) -> QIcon:
    """Ein Emoji als Symbol (für die Leiste links)."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    f = QFont("Segoe UI Emoji" if IS_WIN else ("Apple Color Emoji" if IS_MAC else "Noto Color Emoji"))
    f.setPixelSize(int(size * 0.72))
    p.setFont(f)
    p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, ch)
    p.end()
    return QIcon(pm)


@dataclass
class ModeState:
    """Alles, was zu einem Reiter gehört."""
    doc: QTextDocument
    file: Path | None = None
    last_result: RenderResult | None = None
    last_ok: RenderResult | None = None
    stats: dict = field(default_factory=dict)
    dirty_params: bool = False      # Onshape: Parameter geändert, aber noch nicht gesendet
    unconfirmed: bool = False       # PythonSCAD/FreeCAD: fremder Code, noch nicht mit ▶ Berechnen freigegeben
    findings: list = field(default_factory=list)   # auffällige Zeilen (Sicherheitsprüfung)
