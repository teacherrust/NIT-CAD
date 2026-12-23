"""Seit 1.5.0 gibt es keinen Reiter OpenSCAD mehr: .scad-Dateien werden zum Übersetzen angeboten, nichts geht verloren."""
from types import SimpleNamespace

import pytest
from PySide6.QtWidgets import QMessageBox

import fenster_chat
from conftest import ROOT
from fenster_chat import ChatMixin
from fenster_datei import DateiMixin
from modes import MODES

SCAD = "difference() {\n    cube([20, 20, 5]);\n    cylinder(d = 5, h = 20);\n}\n"


@pytest.fixture
def fenster(tmp_path, monkeypatch):
    """Nur das, was die beiden Methoden vom Fenster brauchen."""
    f = SimpleNamespace(work_dir=tmp_path, meldungen=[], gesendet=[], angeboten=[], seite=None)
    f._status = lambda text, ms=0: f.meldungen.append(text)
    f.send_text = f.gesendet.append
    f.offer_openscad = f.angeboten.append
    f.set_side = lambda s: setattr(f, "seite", s)
    monkeypatch.setattr(fenster_chat.QTimer, "singleShot", lambda ms, fn: fn())
    return f


def test_kein_reiter_und_keine_dateien_mehr():
    assert [m.key for m in MODES] == ["freecad", "solidcraft", "python", "onshape"]
    for ordner in ("app/beispiele", "app/anleitung", "app/dialogpartner", "docs/anleitung"):
        assert not [p for p in (ROOT / ordner).rglob("*") if p.suffix == ".scad" or p.stem in ("scad", "openscad")]


def test_alter_code_liegt_als_datei_da(fenster, tmp_path):
    ChatMixin._keep_openscad(fenster, SCAD, "")
    assert (tmp_path / "openscad.scad").read_text(encoding="utf-8") == SCAD
    assert "openscad.scad" in fenster.meldungen[0]
    ChatMixin._keep_openscad(fenster, SCAD, "")                    # derselbe Code: keine zweite Datei
    assert len(list(tmp_path.glob("*.scad"))) == 1
    ChatMixin._keep_openscad(fenster, "cube(1);\n", "")            # anderer Code: nichts überschreiben
    assert (tmp_path / "openscad.scad").read_text(encoding="utf-8") == SCAD
    assert (tmp_path / "openscad_2.scad").read_text(encoding="utf-8") == "cube(1);\n"


def test_gespeicherte_datei_wird_nicht_kopiert(fenster, tmp_path):
    eigene = tmp_path / "meins.scad"
    eigene.write_text(SCAD, encoding="utf-8")
    ChatMixin._keep_openscad(fenster, SCAD, str(eigene))
    assert [p.name for p in tmp_path.glob("*.scad")] == ["meins.scad"]
    assert fenster.meldungen == []


def test_scad_datei_oeffnen_bietet_uebersetzung_an(fenster, tmp_path):
    datei = tmp_path / "teil.scad"
    datei.write_text(SCAD, encoding="utf-8")
    DateiMixin.open_file(fenster, datei)
    assert fenster.angeboten == [SCAD]


@pytest.mark.parametrize("ja", [True, False])
def test_uebersetzen_nur_auf_wunsch(qt_app, fenster, monkeypatch, ja):
    monkeypatch.setattr(fenster_chat, "QMessageBox", _box(ja))
    ChatMixin.offer_openscad(fenster, SCAD)
    if ja:
        assert fenster.seite == "chat"
        assert SCAD.strip() in fenster.gesendet[0] and "nach PythonSCAD" in fenster.gesendet[0]
    else:
        assert fenster.gesendet == [] and fenster.seite is None


def _box(ja):
    """QMessageBox, die sofort den ersten (Übersetzen) oder zweiten Knopf (Abbrechen) drückt."""
    class Box(QMessageBox):
        def __init__(self, _eltern):
            super().__init__()
            self.knoepfe = []

        def addButton(self, *a):
            self.knoepfe.append(super().addButton(*a))
            return self.knoepfe[-1]

        def exec(self):
            return 0

        def clickedButton(self):
            return self.knoepfe[0 if ja else 1]
    return Box
