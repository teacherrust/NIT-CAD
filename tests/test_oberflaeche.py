"""Editor und Fenster ohne das ganze Programm: Schriftgröße, markierte Änderungen, Druck-Check, Unterschied."""
import pytest

import aenderungen
import druckcheck
from test_druckcheck import quader

ALT = "breite = 20\nhoehe = 10\ntiefe = 5\n# alt\nshow(cube([breite, tiefe, hoehe]))\n"
NEU = "breite = 35\nhoehe = 10\nradius = 2\ntiefe = 5\nshow(cube([breite, tiefe, hoehe]))\n"


@pytest.fixture
def editor(qt_app):
    from editor import CodeEditor
    e = CodeEditor()
    e.use_document(e.new_document("python"))
    e.resize(500, 300)
    yield e
    e.deleteLater()


def markiere(editor, alt=ALT, neu=NEU):
    editor.set_code(neu)
    editor.set_changes(aenderungen.vergleiche(alt, neu), alt)


def test_geaenderte_zeilen(editor):
    markiere(editor)
    assert editor.changed_lines() == [0, 2, 4]                  # geändert, neu, davor gelöscht
    assert editor.changes.zahlen == (1, 1, 1)
    assert editor.grab().width() == 500                         # zeichnen klappt
    doc = editor.document()
    assert "breite = 20" in editor._change_tip(doc.findBlockByNumber(0))
    assert "# alt" in editor._change_tip(doc.findBlockByNumber(4))
    assert editor._change_tip(doc.findBlockByNumber(1)) == ""


def test_markierung_wandert_beim_tippen_mit(editor):
    markiere(editor)
    c = editor.textCursor()
    c.setPosition(0)
    c.insertText("# neu davor\n\n")
    assert editor.changed_lines() == [2, 4, 6]
    editor.goto_line(1)
    springt = []
    for _ in range(4):
        editor.next_change()
        springt.append(editor.textCursor().blockNumber())
    assert springt == [2, 4, 6, 2]                              # am Ende wieder von vorn


def test_markierung_gehoert_zum_reiter(editor):
    markiere(editor)
    erstes = editor.document()
    editor.use_document(editor.new_document("python"))
    assert editor.changes is None and editor.changed_lines() == []
    editor.use_document(erstes)
    assert editor.changed_lines() == [0, 2, 4]
    editor.set_code("x = 1\n")
    assert editor.changes is None


def test_schriftgroesse_gilt_fuer_alle_reiter(editor):
    anderes = editor.new_document("python")
    gemeldet = []
    editor.font_size_changed.connect(gemeldet.append)
    editor.set_font_size(18)
    assert editor.font().pointSize() == 18 and anderes.defaultFont().pointSize() == 18
    assert editor.new_document("python").defaultFont().pointSize() == 18
    editor.set_font_size(500)
    editor.set_font_size(1)
    assert gemeldet == [18, editor.SCHRIFT_MAX, editor.SCHRIFT_MIN]


def test_unterschied_fenster(qt_app):
    from PySide6.QtGui import QFont
    from unterschied_dialog import UnterschiedDialog, als_html
    text = als_html("a < b\nc\n", "a < d\nc\n")
    assert "a &lt; b" in text and "a &lt; d" in text and "−" in text
    dlg = UnterschiedDialog(None, "Test", ALT, ALT, QFont())
    assert "gleich" in dlg.findChildren(type(dlg.children()[1]))[0].text()
    dlg.close()


class Ansicht:
    def __init__(self):
        self.markiert = None

    def mark_triangles(self, ids):
        self.markiert = ids

    def set_view(self, name):
        self.blick = name


def test_druck_dialog(qt_app):
    from druck_dialog import DruckDialog
    # Tisch: Platte auf einem Fuß → Überhang ringsum
    g = druckcheck.untersuche(quader(20, 20, 0, 40, 40, 30) + quader(0, 0, 30, 60, 60, 35))
    cfg, ansicht = {}, Ansicht()
    dlg = DruckDialog(None, "Tisch <1>", g, cfg, "PrusaSlicer", ansicht)
    dlg.show()
    assert dlg.ergebnis.warnungen and ansicht.markiert == g.markiert != []
    assert not dlg.frage.isHidden() and dlg.drucker.currentIndex() == -1
    dlg.liste.linkActivated.emit("unten")
    assert ansicht.blick == "unten"
    vorher = dlg.ergebnis.gewicht
    dlg.fuellung.setValue(100)
    assert dlg.ergebnis.gewicht > vorher
    dlg.close()
    assert "druckbett" not in cfg and cfg["druck_fuellung"] == 100       # Drucker nicht gewählt: wieder fragen
    assert ansicht.markiert == []

    dlg = DruckDialog(None, "Tisch", g, cfg, "", ansicht)
    dlg.show()
    i = dlg.drucker.findText("Prusa MINI")
    dlg.drucker.setCurrentIndex(i)
    dlg.drucker.activated.emit(i)
    dlg.immer.setChecked(False)
    dlg.reject()                                                        # Esc
    assert cfg["druckbett"] == [180, 180, 180] and cfg["druckcheck"] is False

    dlg = DruckDialog(None, "Tisch", g, cfg, "", ansicht)
    dlg.show()
    assert dlg.frage.isHidden() and dlg.drucker.currentData() is not None
    dlg.bett[0].setValue(50)
    assert dlg.drucker.currentIndex() == 0 and any("Druckbett" in h.text for h in dlg.ergebnis.warnungen)
    gesendet = []
    dlg.an_slicer.connect(lambda: gesendet.append(True))
    dlg.b_slicer.click()
    assert gesendet == [True] and cfg["druckbett"] == [50, 180, 180]


def test_druckcheck_vor_dem_slicer(qt_app, tmp_path, monkeypatch):
    """🖨: beim ersten Mal und bei Warnungen das Fenster, sonst gleich der Slicer mit Gewicht in der Statuszeile."""
    from types import SimpleNamespace

    from PySide6.QtWidgets import QWidget

    import fenster_weitergeben
    from test_zeichnung import stl
    gespeichert, gesendet = [], []
    monkeypatch.setattr(fenster_weitergeben, "save_config", lambda cfg: gespeichert.append(dict(cfg)))

    class Fenster(fenster_weitergeben.WeitergebenMixin, QWidget):
        def __init__(self, dreiecke):
            super().__init__()
            self.cfg, self.selbsttest, self._druck_dlg, self.tabs = {}, False, None, QWidget(self)
            self.viewer = Ansicht()
            self.viewer.show_model = lambda: None
            self.lade(dreiecke)

        def lade(self, dreiecke):
            ok = SimpleNamespace(stl_path=stl(tmp_path / "teil.stl", dreiecke), code="x")
            self.st = SimpleNamespace(last_ok=ok, last_result=None, file=None)

        def current_slicer(self):
            return None

        def _model_is_current(self, _was):
            return True

        def _open_in_slicer(self, verbrauch=""):
            gesendet.append(verbrauch)

    w = Fenster(quader(0, 0, 0, 40, 30, 10))
    w.send_to_slicer()
    assert w._druck_dlg is not None and gesendet == []                  # Drucker noch nie gewählt
    w._druck_dlg.b_slicer.click()
    assert gesendet == [""] and w._druck_dlg is None and gespeichert[-1]["druckbett"] == [220, 220, 250]
    w.send_to_slicer()
    assert w._druck_dlg is None and len(gesendet) == 2 and "g PLA" in gesendet[1]

    w.lade(quader(0, 0, 0, 400, 30, 10))                                # zu groß: Fenster, kein Slicer
    w.send_to_slicer()
    assert w._druck_dlg is not None and len(gesendet) == 2
    w._druck_dlg.immer.setChecked(False)
    w.close_druckcheck()
    assert w._druck_dlg is None and w.cfg["druckcheck"] is False
    w.send_to_slicer()
    assert gesendet[2:] == [""]                                         # Prüfung abgeschaltet

    w.cfg["druckcheck"] = True
    w.st.last_ok.stl_path.write_text("keine STL-Datei")                 # Fehler im Check: Slicer öffnet trotzdem
    w.send_to_slicer()
    assert len(gesendet) == 4


def test_unterschied_im_verlauf(monkeypatch):
    from types import SimpleNamespace

    from fenster_code import CodeMixin
    codes = {1: "a", 2: "x", 3: "b", 4: "c"}
    v = {nr: SimpleNamespace(nr=nr, lang="freecad" if nr == 2 else "python") for nr in codes}
    gezeigt = []

    class Fenster(CodeMixin):
        history = SimpleNamespace(versions=list(v.values()), code_of=lambda x: codes[x.nr])
        editor = SimpleNamespace(toPlainText=lambda: "jetzt")

        def _show_difference(self, titel, alt, neu):
            gezeigt.append((titel, alt, neu))

    w = Fenster()
    assert w._version_before(v[1]) is None and w._version_before(v[2]) is None      # nur derselbe Reiter zählt
    w.compare_version(v[3])
    w.compare_version(v[3], mit_editor=True)
    assert gezeigt == [("Unterschied: v1 → v3", "a", "b"), ("Unterschied: v3 → Code im Editor", "b", "jetzt")]
