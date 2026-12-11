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


@pytest.fixture(autouse=True)
def eigene_einstellungen(tmp_path, monkeypatch):
    """Jeder Test bekommt eine leere config.json im Testordner."""
    monkeypatch.setenv("NITCAD_CONFIG", str(tmp_path / "config.json"))


def beispiel(name: str) -> str:
    return (BEISPIELE / name).read_text(encoding="utf-8")
