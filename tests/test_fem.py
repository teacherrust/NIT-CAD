"""FEM ohne FreeCAD: Bedienung im Reiter FEM, Auftrag an fem_runner.py und die Umgehung für FreeCAD 26.3
(gmsh.dll sucht libomp140.x86_64.dll, FreeCAD liefert nur libomp.dll). Mit FreeCAD: test_fem_rechnet.py."""
from __future__ import annotations

import os
from types import SimpleNamespace

import pytest
from PySide6.QtCore import QObject, Signal

import fem
import fem_runner

NAME = "libomp140.x86_64.dll"


@pytest.fixture
def gmsh(tmp_path):
    d = tmp_path / "FreeCAD" / "bin"
    d.mkdir(parents=True)
    (d / "gmsh.dll").write_bytes(b"MZ\0\0KERNEL32.dll\0" + NAME.encode() + b"\0ann.dll\0")
    (d / "libomp.dll").write_bytes(b"MZ OpenMP")
    return d


def test_kopie_unter_dem_gesuchten_namen(gmsh, tmp_path):
    ablage = tmp_path / "fem" / "gmsh"
    assert fem_runner.fehlende_bibliothek(str(gmsh), str(ablage)) == str(ablage)
    assert (ablage / NAME).read_bytes() == b"MZ OpenMP"
    assert sorted(p.name for p in gmsh.iterdir()) == ["gmsh.dll", "libomp.dll"], "FreeCAD bleibt unverändert"


def test_kopie_folgt_einem_freecad_update(gmsh, tmp_path):
    fem_runner.fehlende_bibliothek(str(gmsh), str(tmp_path / "g"))
    (gmsh / "libomp.dll").write_bytes(b"MZ OpenMP, neuere Version")
    os.utime(gmsh / "libomp.dll", (2_000_000_000, 2_000_000_000))
    fem_runner.fehlende_bibliothek(str(gmsh), str(tmp_path / "g"))
    assert (tmp_path / "g" / NAME).read_bytes() == b"MZ OpenMP, neuere Version"


@pytest.mark.parametrize("fall", ["gmsh braucht sie nicht", "schon vorhanden", "keine libomp.dll", "kein gmsh.dll"])
def test_sonst_wird_nichts_kopiert(gmsh, tmp_path, fall):
    if fall == "gmsh braucht sie nicht":
        (gmsh / "gmsh.dll").write_bytes(b"MZ\0libiomp5md.dll\0")
    elif fall == "schon vorhanden":
        (gmsh / NAME).write_bytes(b"MZ echt")
    elif fall == "keine libomp.dll":
        (gmsh / "libomp.dll").unlink()
    else:
        (gmsh / "gmsh.dll").unlink()
    assert fem_runner.fehlende_bibliothek(str(gmsh), str(tmp_path / "g")) == ""
    assert not (tmp_path / "g").exists()


# ------------------------------------------------------------------ Bedienung (ohne FreeCAD und ohne 3D-Ansicht)
class _Ansicht(QObject):
    face_clicked = Signal(int, str)

    def __init__(self):
        super().__init__()
        self.marken: list = []

    def set_face_states(self, fixed=(), loads=()):
        self.marken = list(loads)

    def load_faces(self, path, fixed=(), loads=()):
        self.marken = list(loads)

    def __getattr__(self, name):            # alles andere (show_model, set_pick …) ist hier unwichtig
        return lambda *a, **k: None


@pytest.fixture
def panel(qt_app, tmp_path):
    import fem_panel
    win = SimpleNamespace(cfg={}, viewer=_Ansicht(), tool_map=lambda: {"freecad": SimpleNamespace(ok=False, gui="")},
                          states={k: SimpleNamespace(last_ok=None) for k in fem.FEM_MODES}, _status=lambda *a: None)
    p = fem_panel.FemPanel(win, tmp_path)
    p.set_mode("freecad")
    p.st.faces = [{"t": "Plane", "c": [x, 0, 0], "n": [1, 0, 0], "a": 100} for x in (0, 50, 100)]
    return p


def test_beschriftung_passt_zur_farbskala(panel):
    assert panel.cb_limit.text() == "rot = Festigkeit erreicht"
    panel.win.cfg["fem_farben"] = "viridis"
    panel.apply_colors()
    assert panel.cb_limit.text() == "gelb = Festigkeit erreicht"


def test_gleiche_eigenfrequenzen():
    """FreeCAD 26.3 bricht beim Einlesen ab, wenn zwei Eigenformen genau dieselbe Frequenz haben."""
    assert fem_runner.verschieden([833.7, 833.7, 833.7, 5003.7]) == [833.7, 833.701, 833.702, 5003.7]
    assert fem_runner.verschieden([]) == []


def _art(p, kennung):
    p.art.setCurrentIndex([a[1] for a in fem.ANALYSEN].index(kennung))


def test_zwei_kraefte_auf_einer_flaeche(panel):
    assert "Einspannung" in panel.aufgabe().fehlt()
    panel._on_face(0, "fixed")
    assert "Kraftfläche" in panel.aufgabe().fehlt()
    panel._on_face(2, "load")
    panel.force.setValue(60)
    panel._add_load()
    panel._on_face(2, "load")
    panel.force.setValue(80)
    panel.dir.setCurrentIndex(4)
    assert not panel.aufgabe().fehlt()
    assert panel.aufgabe().auftrag()["loads"] == [{"faces": [2], "force": 60, "direction": [0, 0, -1]},
                                                  {"faces": [2], "force": 80, "direction": [0, 1, 0]}]
    assert [(m["label"], m["active"]) for m in panel.win.viewer.marken] == [("F1", False), ("F2", True)]
    panel.which.setCurrentIndex(0)
    assert (panel.force.value(), panel.dir.currentIndex()) == (60, 0)
    panel._on_face(2, "fixed")          # eingespannt: beide Kräfte sind dort weg
    assert "Kraftfläche" in panel.aufgabe().fehlt()
    panel._del_load()
    assert len(panel.st.kraefte) == 1 and panel.force.value() == 80 and not panel.b_del.isEnabled()


def test_waerme_und_kuehlung(panel):
    _art(panel, "thermal")
    assert "warme Fläche" in panel.aufgabe().fehlt()
    panel._on_face(0, "fixed")
    panel._on_face(0, "load")           # eingespannt und warm zugleich ist erlaubt
    panel.dir.setCurrentIndex(1)
    assert panel.force.suffix() == " W" and panel.force.value() == 5
    a = panel.aufgabe().auftrag()
    assert a["fixed"] == [0] and a["heat"] == [{"faces": [0], "kind": "power", "value": 5}]
    assert (a["ambient"], a["film"]) == (20, 10) and "loads" not in a
    panel.cool.setCurrentIndex(3)
    assert "nirgends abfließen" in panel.aufgabe().fehlt()
    panel._add_load()
    panel._on_face(0, "load")           # zwei Temperaturen an einer Fläche: die neue ersetzt die alte
    assert [sorted(x.flaechen) for x in panel.st.waerme] == [[], [0]]


def test_eigenfrequenzen_gehen_ohne_einspannung(panel):
    _art(panel, "modal")
    assert not panel.aufgabe().fehlt() and panel.aufgabe().auftrag()["fixed"] == []
    assert panel.load_row.isHidden() and not panel.b_fix.isHidden()


def test_flaechen_nach_aenderung_wiederfinden(panel):
    panel._on_face(0, "fixed")
    panel._on_face(2, "load")
    neu = [{"t": "Plane", "c": [x, 0, 0], "n": [1, 0, 0], "a": 100} for x in (104, 0)]
    panel._rematch(panel.st, neu)
    assert panel.st.fixed == {1} and panel.st.kraefte[0].flaechen == {0}


def _zeige(p, **summary):
    s = {"nodes": 10, "elements": 5, "element_size": 1, "seconds": 1, "mass_g": 1, "kind": p.analyse, **summary}
    p._model = lambda: SimpleNamespace(step_path="modell.step")
    p._solve_step, p._solve_task = "modell.step", p.aufgabe()
    p._on_finished("solve", True, "", {"path": "x", "P": [0, 0, 0, 100, 0, 0], "summary": s})
    return p.result.text(), p.report_text()


def test_ergebnistexte(panel):
    panel._on_face(0, "fixed")
    panel._on_face(2, "load")
    text, _ = _zeige(panel, vm_max=100, vm_p99=90, vm_max_at=[0, 0, 0], u_max=0.5)
    assert "versagt" in text and "Kraft 50,0 N" in text          # PLA hält 50 N/mm²
    assert "Kraft 50 N auf 1 Fläche(n)" in panel.report_text()
    panel.force.setValue(10)
    assert panel.st.result is None, "andere Kraft: das alte Ergebnis gilt nicht mehr"

    _art(panel, "modal")
    text, bericht = _zeige(panel, freqs=[50.04, 1234.5])
    assert "50,0 Hz" in text and "1.234 Hz" in text and "3.000 Umdrehungen" in text and "50.0 Hz, 1234.5 Hz" in bericht

    _art(panel, "thermal")
    panel._on_face(1, "load")
    text, bericht = _zeige(panel, t_max=60, t_min=20, t_max_at=[0, 0, 0])
    assert "60,0 °C" in text and "zu heiß" in text and "Vergleichsspannung" not in text
    assert "Umgebung 20 °C" in bericht
