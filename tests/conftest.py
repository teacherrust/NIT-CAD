"""Gemeinsames für die Tests: app/ in den Suchpfad, Qt ohne Bildschirm, nie echte Einstellungen."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"
BEISPIELE = APP / "beispiele"
sys.path.insert(0, str(APP))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("NITCAD_LANG", "de")     # die Tests prüfen deutsche Texte; Englisch: test_sprache.py
if sys.platform == "win32":   # ohne Bildschirm kennt Qt unter Windows sonst keine Schriften (PDF ohne Text)
    os.environ.setdefault("QT_QPA_FONTDIR", os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"))


@pytest.fixture(autouse=True)
def eigene_einstellungen(tmp_path, monkeypatch):
    """Jeder Test bekommt eine leere config.json im Testordner."""
    monkeypatch.setenv("NITCAD_CONFIG", str(tmp_path / "config.json"))


@pytest.fixture(scope="session")
def qt_app():
    """Eine QApplication für Tests, die zeichnen (Bilder, PDF, Fenster)."""
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def beispiel(name: str) -> str:
    return (BEISPIELE / name).read_text(encoding="utf-8")
