"""Reiter „FEM“: Flächen wählen, Kraft und Werkstoff einstellen, rechnen, Ergebnis anzeigen (Oberstufe)."""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QDoubleSpinBox, QGridLayout, QHBoxLayout, QLabel,
                               QMessageBox, QPushButton, QRadioButton, QScrollArea, QSlider, QStackedWidget,
                               QVBoxLayout, QWidget)

import theme
from config import IS_WIN
from fem import FEM_MODES, NETZE, RICHTUNGEN, WERKSTOFFE, FemRunner
from sprache import dezimal, t, tausender

UEBERHOEHUNG = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000]


@dataclass
class FemState:
    step: str = ""                       # STEP-Datei, zu der die Flächen gehören
    faces: list = field(default_factory=list)
    faces_path: Path | None = None
    fixed: set = field(default_factory=set)
    load: set = field(default_factory=set)
    sig: dict = field(default_factory=dict)    # Flächennummer → Merkmale (zum Wiederfinden nach Änderungen)
    result: dict | None = None
    result_step: str = ""


def de(v: float, digits: int = 2) -> str:
    if v == 0:
        return "0"
    if abs(v) < 0.01:
        return dezimal(f"{v:.2e}")
    return dezimal(f"{v:.{digits}f}")


class FemPanel(QWidget):
    def __init__(self, win, render_dir: Path, parent=None):
        super().__init__(parent)
        self.win = win
        self.runner = FemRunner(render_dir, self)
        self.runner.started.connect(self._on_started)
        self.runner.finished.connect(self._on_finished)
        self.states: dict[str, FemState] = {k: FemState() for k in FEM_MODES}
        self.key = ""
        self.active = False
        self._after_faces = None
        self._build()
        win.viewer.face_clicked.connect(self._on_face)

    # ------------------------------------------------------------------ Oberfläche
    def _build(self):
        self.stack = QStackedWidget()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.stack)

        off = QLabel(t("<p style='font-size:13px'><b>FEM – Festigkeit berechnen</b></p>"
                       "<p>FEM gibt es in den Reitern <b>FreeCAD</b> und <b>SolidCraft</b>, weil dort echte Flächen "
                       "entstehen (STEP). Gerechnet wird mit FreeCAD (Gmsh und CalculiX).</p>"
                       "<p>OpenSCAD und PythonSCAD liefern nur ein Dreiecksnetz zum Drucken – das reicht für FEM nicht.</p>",
                       "<p style='font-size:13px'><b>FEM – calculating strength</b></p><p>FEM is available in the "
                       "<b>FreeCAD</b> and <b>SolidCraft</b> tabs, because they create real faces (STEP). FreeCAD "
                       "does the calculation (Gmsh and CalculiX).</p><p>OpenSCAD and PythonSCAD only give you a "
                       "mesh of triangles for printing – that is not enough for FEM.</p>"))
        off.setWordWrap(True)
        off.setAlignment(Qt.AlignmentFlag.AlignTop)
        off.setContentsMargins(12, 10, 12, 10)
        self.stack.addWidget(off)

        page = QWidget()
        g = QGridLayout(page)
        g.setContentsMargins(10, 8, 10, 8)
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(6)
        r = 0
        head = QLabel(t("<b>Festigkeit prüfen (FEM)</b> – wo wird mein Teil am stärksten belastet, hält es? "
                        "<a href='guide:fem'>Anleitung FEM</a>",
                        "<b>Check strength (FEM)</b> – where is my part stressed most, will it hold? <a "
                        "href='guide:fem'>FEM guide</a>"))
        head.setWordWrap(True)
        head.linkActivated.connect(lambda _: self.win.show_guide("fem"))
        g.addWidget(head, r, 0, 1, 4)
        r += 1

        g.addWidget(QLabel(t("<b>1</b> Flächen:", "<b>1</b> Faces:")), r, 0)
        self.b_fix = QPushButton(t("📌 Einspannung wählen", "📌 Choose fixed faces"))
        self.b_fix.setToolTip(t("Im 3D-Bild die Flächen anklicken, an denen das Teil festgehalten wird (blau).",
                                "In the 3D view, click the faces where the part is held in place (blue)."))
        self.b_load = QPushButton(t("➜ Kraftfläche wählen", "➜ Choose load faces"))
        self.b_load.setToolTip(t("Im 3D-Bild die Flächen anklicken, auf die die Kraft wirkt (rot).",
                                 "In the 3D view, click the faces on which the force acts (red)."))
        for b in (self.b_fix, self.b_load):
            b.setCheckable(True)
        self.b_fix.clicked.connect(lambda on: self._pick("fixed" if on else None))
        self.b_load.clicked.connect(lambda on: self._pick("load" if on else None))
        b_clear = QPushButton(t("Auswahl löschen", "Clear selection"))
        b_clear.clicked.connect(self._clear_selection)
        g.addWidget(self.b_fix, r, 1)
        g.addWidget(self.b_load, r, 2)
        g.addWidget(b_clear, r, 3)
        r += 1
        self.sel_label = QLabel()
        theme.style(self.sel_label, "color:$muted")
        g.addWidget(self.sel_label, r, 1, 1, 3)
        r += 1

        g.addWidget(QLabel(t("<b>2</b> Kraft:", "<b>2</b> Force:")), r, 0)
        self.force = QDoubleSpinBox()
        self.force.setRange(0.01, 1e7)
        self.force.setDecimals(1)
        self.force.setValue(50)
        self.force.setSuffix(" N")
        self.force.setToolTip(t("1 N ≈ Gewichtskraft von 100 g, 10 N ≈ 1 kg", "1 N ≈ weight of 100 g, 10 N ≈ 1 kg"))
        self.dir = QComboBox()
        for text, _ in RICHTUNGEN:
            self.dir.addItem(text)
        self.dir.currentIndexChanged.connect(self._update_arrows)
        g.addWidget(self.force, r, 1)
        g.addWidget(self.dir, r, 2, 1, 2)
        r += 1

        g.addWidget(QLabel(t("<b>3</b> Werkstoff:", "<b>3</b> Material:")), r, 0)
        self.mat = QComboBox()
        for w in WERKSTOFFE:
            self.mat.addItem(w.name)
        self.mat.currentIndexChanged.connect(self._update_mat_label)
        self.mat_label = QLabel()
        theme.style(self.mat_label, "color:$muted")
        self.mat_label.setWordWrap(True)
        g.addWidget(self.mat, r, 1)
        g.addWidget(self.mat_label, r, 2, 1, 2)
        r += 1

        g.addWidget(QLabel(t("<b>4</b> Netz:", "<b>4</b> Mesh:")), r, 0)
        self.mesh = QComboBox()
        for text, _ in NETZE:
            self.mesh.addItem(text)
        self.mesh.setCurrentIndex(1)
        self.b_run = QPushButton(t("▶ FEM berechnen", "▶ Calculate FEM"))
        self.b_run.setStyleSheet("font-weight:600; padding:4px 14px;")
        self.b_run.clicked.connect(self.solve)
        self.b_cancel = QPushButton(t("Abbrechen", "Cancel"))
        self.b_cancel.clicked.connect(lambda: self.runner.cancel())
        self.b_cancel.hide()
        g.addWidget(self.mesh, r, 1)
        g.addWidget(self.b_run, r, 2)
        g.addWidget(self.b_cancel, r, 3)
        r += 1

        self.result = QLabel()
        self.result.setWordWrap(True)
        self.result.setTextFormat(Qt.TextFormat.RichText)
        self.result.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        theme.style(self.result, "background:$panel_bg; border:1px solid $panel_border; border-radius:6px; padding:6px;")
        g.addWidget(self.result, r, 0, 1, 4)
        r += 1

        show = QWidget()
        sl = QHBoxLayout(show)
        sl.setContentsMargins(0, 0, 0, 0)
        self.rb_vm = QRadioButton(t("Spannung", "Stress"))
        self.rb_u = QRadioButton(t("Verschiebung", "Displacement"))
        self.rb_vm.setChecked(True)
        grp = QButtonGroup(self)
        grp.addButton(self.rb_vm)
        grp.addButton(self.rb_u)
        self.rb_vm.toggled.connect(self._display_changed)
        self.cb_limit = QCheckBox(t("rot = Festigkeit erreicht", "red = strength reached"))
        self.cb_limit.setToolTip(t("Farbskala endet bei der Festigkeit des Werkstoffs: rote Stellen würden versagen.",
                                   "The colour scale ends at the strength of the material: red areas would fail."))
        self.cb_limit.toggled.connect(self._display_changed)
        self.scale = QSlider(Qt.Orientation.Horizontal)
        self.scale.setRange(0, len(UEBERHOEHUNG) - 1)
        self.scale.setToolTip(t("Verformung überhöht darstellen (die echte Verformung ist meist winzig)",
                                "Exaggerate the deformation (the real deformation is usually tiny)"))
        self.scale.valueChanged.connect(self._display_changed)
        self.scale_label = QLabel()
        b_model = QPushButton(t("Modell", "Model"))
        b_model.setToolTip(t("Zurück zur normalen Ansicht", "Back to the normal view"))
        b_model.clicked.connect(self.show_model)
        sl.addWidget(QLabel(t("Anzeige:", "Show:")))
        sl.addWidget(self.rb_vm)
        sl.addWidget(self.rb_u)
        sl.addWidget(self.cb_limit)
        sl.addWidget(QLabel(t("  Überhöhung:", "  Exaggeration:")))
        sl.addWidget(self.scale, 1)
        sl.addWidget(self.scale_label)
        sl.addWidget(b_model)
        self.show_row = show
        g.addWidget(show, r, 0, 1, 4)
        r += 1

        act = QWidget()
        al = QHBoxLayout(act)
        al.setContentsMargins(0, 0, 0, 0)
        self.b_chat = QPushButton(t("💬 Ergebnis an den Chat", "💬 Result to chat"))
        self.b_chat.setToolTip(t("Zusammenfassung in das Chat-Eingabefeld einfügen, z. B. um Verbesserungen zu besprechen",
                                 "Put a summary into the input box of the chat, e.g. to discuss improvements"))
        self.b_chat.clicked.connect(self.send_to_chat)
        self.b_fc = QPushButton(t("🧩 FEM in FreeCAD öffnen", "🧩 Open FEM in FreeCAD"))
        self.b_fc.setToolTip(t("Die ganze Analyse (Netz, Randbedingungen, Ergebnis) in FreeCAD ansehen",
                               "View the whole analysis (mesh, boundary conditions, result) in FreeCAD"))
        self.b_fc.clicked.connect(self.open_in_freecad)
        al.addWidget(self.b_chat)
        al.addWidget(self.b_fc)
        al.addStretch(1)
        g.addWidget(act, r, 0, 1, 4)
        r += 1
        g.setRowStretch(r, 1)
        g.setColumnStretch(2, 1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setWidget(page)
        self.stack.addWidget(scroll)
        self._update_mat_label()
        self._refresh()

    # ------------------------------------------------------------------ Zustand
    @property
    def st(self) -> FemState | None:
        return self.states.get(self.key)

    def _model(self):
        """Letztes gültiges Modell des aktuellen Reiters mit STEP-Datei."""
        ok = self.win.states[self.key].last_ok if self.key in FEM_MODES else None
        return ok if ok and ok.step_path and ok.step_path.exists() else None

    def _freecad(self):
        t = self.win.tool_map()["freecad"]
        return t if t.ok else None

    def set_mode(self, key: str):
        self._pick(None, quiet=True)
        self.key = key
        self.stack.setCurrentIndex(1 if key in FEM_MODES else 0)
        self._refresh()
        if self.active:
            self._show_current()

    def activate(self, on: bool):
        """Der Reiter FEM wurde geöffnet bzw. verlassen."""
        self.active = on
        if not on:
            self._pick(None, quiet=True)
            self.win.viewer.show_model()
        else:
            self._show_current()

    def _show_current(self):
        st = self.st
        if st is None:
            return
        model = self._model()
        if model and st.result and st.result_step == str(model.step_path):
            self.win.viewer.load_fem(Path(st.result["path"]), self._quantity(), self._scale_value(), self._vmax())
        elif model and st.faces_path and st.step == str(model.step_path) and st.faces_path.exists():
            self.win.viewer.load_faces(st.faces_path, st.fixed, st.load, self._direction())

    def model_changed(self, key: str):
        """Neues Modell berechnet: Flächen und Ergebnis passen nicht mehr."""
        st = self.states.get(key)
        if st is None:
            return
        st.result = None
        if key == self.key:
            self._pick(None, quiet=True)
            self._refresh()

    def _refresh(self):
        st = self.st
        if st is None:
            return
        model = self._model()
        fresh = bool(model and st.step == str(model.step_path))
        nf, nl = len(st.fixed), len(st.load)
        txt = t(f"<span style='color:{theme.c('blue')}'>■</span> Einspannung: {nf} Fläche{'n' if nf != 1 else ''}" \
                f" &nbsp; <span style='color:{theme.c('red2')}'>■</span> Kraft: {nl} Fläche{'n' if nl != 1 else ''}",
                f"<span style='color:{theme.c('blue')}'>■</span> Fixed: {nf} face{'s' if nf != 1 else ''} &nbsp; "
                f"<span style='color:{theme.c('red2')}'>■</span> Load: {nl} face{'s' if nl != 1 else ''}")
        if (nf or nl) and model and not fresh:
            txt += t(" &nbsp;<i>(Modell geändert – wird beim Rechnen neu zugeordnet)</i>",
                     " &nbsp;<i>(model changed – will be matched again when calculating)</i>")
        self.sel_label.setText(txt)
        has_res = bool(st.result and model and st.result_step == str(model.step_path))
        self.show_row.setEnabled(has_res)
        self.b_chat.setEnabled(has_res)
        self.b_fc.setEnabled(has_res and bool(st.result.get("fcstd")) and bool(self._freecad() and self._freecad().gui))
        if not has_res:
            if not self._freecad():
                self.result.setText(t("<b>FreeCAD fehlt.</b> FEM rechnet mit FreeCAD – bitte installieren oder über "
                                      "❓ Hilfe → CAD-Programme als portable Version laden.",
                                      "<b>FreeCAD is missing.</b> FEM uses FreeCAD for the calculation – please "
                                      "install it or download it as a portable version under ❓ Help → CAD programs."))
            elif not model:
                self.result.setText(t("Zuerst ein Modell berechnen (▶ Berechnen). Dann Einspannung und Kraftfläche "
                                      "im 3D-Bild anklicken und „▶ FEM berechnen“.",
                                      "Build a model first (▶ Build). Then click the fixed faces and the load "
                                      "faces in the 3D view and press “▶ Calculate FEM”."))
            else:
                self.result.setText(t("Einspannung (blau) und Kraftfläche (rot) im 3D-Bild anklicken, Kraft und "
                                      "Werkstoff einstellen, dann „▶ FEM berechnen“.",
                                      "Click the fixed faces (blue) and the load faces (red) in the 3D view, set "
                                      "force and material, then press “▶ Calculate FEM”."))

    def apply_theme(self):
        """Hell/Dunkel umgeschaltet: die farbigen Texte neu schreiben."""
        st = self.st
        if st is None:
            return
        self._refresh()
        model = self._model()
        if st.result and model and st.result_step == str(model.step_path):
            self.result.setText(self._summary_html(st.result))

    def _update_mat_label(self):
        w = WERKSTOFFE[self.mat.currentIndex()]
        self.mat_label.setText(f"E = {tausender(w.E)} N/mm², {w.R_name} ≈ {w.R:g} N/mm²")
        self.mat_label.setToolTip(w.hinweis)
        st = self.st
        if st and st.result:
            self.result.setText(self._summary_html(st.result))
            self._display_changed()

    def _direction(self):
        return RICHTUNGEN[self.dir.currentIndex()][1]

    # ------------------------------------------------------------------ Flächen wählen
    def _pick(self, mode, quiet=False):
        self.b_fix.setChecked(mode == "fixed")
        self.b_load.setChecked(mode == "load")
        if quiet:
            self.win.viewer.set_pick(None)
            return
        if mode is None:
            self.win.viewer.set_pick(None)
            return
        self._ensure_faces(lambda: self._enter_pick(mode))

    def _enter_pick(self, mode):
        self.b_fix.setChecked(mode == "fixed")
        self.b_load.setChecked(mode == "load")
        st = self.st
        self.win.viewer.load_faces(st.faces_path, st.fixed, st.load, self._direction())
        self.win.viewer.set_pick(mode)
        self.win._status(t("Flächen im 3D-Bild anklicken (nochmal klicken = abwählen). Drehen mit gedrückter Maus.",
                           "Click faces in the 3D view (click again = deselect). Rotate with the mouse button held "
                           "down."), 8000)

    def _ensure_faces(self, then):
        """Flächen des aktuellen Modells laden (einmal je Modell), dann then() aufrufen."""
        st, model, fc = self.st, self._model(), self._freecad()
        if not model:
            self._pick(None, quiet=True)
            QMessageBox.information(self, "FEM", t("Zuerst ein Modell berechnen (▶ Berechnen).",
                                                   "Build a model first (▶ Build)."))
            return
        if not fc:
            self._pick(None, quiet=True)
            QMessageBox.warning(self, "FEM", t("FEM rechnet mit FreeCAD. FreeCAD wurde nicht gefunden "
                                  "(❓ Hilfe → CAD-Programme).",
                                               "FEM uses FreeCAD for the calculation. FreeCAD was not found (❓ "
                                               "Help → CAD programs)."))
            return
        if st.step == str(model.step_path) and st.faces_path and st.faces_path.exists():
            then()
            return
        self._after_faces = then
        self._faces_step = str(model.step_path)
        self.runner.faces(fc, model.step_path, self.key)

    def _on_face(self, face: int, mode: str):
        st = self.st
        if st is None or not (0 <= face < len(st.faces)):
            return
        mine, other = (st.fixed, st.load) if mode == "fixed" else (st.load, st.fixed)
        if face in mine:
            mine.discard(face)
        else:
            mine.add(face)
            other.discard(face)
            st.sig[face] = st.faces[face]
        self.win.viewer.set_face_states(st.fixed, st.load, self._direction())
        st.result = None
        self._refresh()

    def _clear_selection(self):
        st = self.st
        if st is None:
            return
        st.fixed.clear()
        st.load.clear()
        st.result = None
        self.win.viewer.set_face_states((), (), self._direction())
        self._refresh()

    def _update_arrows(self):
        st = self.st
        if st and st.faces:
            self.win.viewer.set_face_states(st.fixed, st.load, self._direction())

    def _rematch(self, st: FemState, faces: list):
        """Gewählte Flächen nach einer Modelländerung wiederfinden (gleiche Art, Richtung, nächster Mittelpunkt)."""
        if not faces:
            return
        xs = [f["c"] for f in faces]
        diag = math.dist([min(c[i] for c in xs) for i in range(3)], [max(c[i] for c in xs) for i in range(3)]) or 1

        def match(old):
            best, bd = None, 0.3 * diag
            for j, f in enumerate(faces):
                if f["t"] != old["t"] or sum(a * b for a, b in zip(f["n"], old["n"])) < 0.97:
                    continue
                d = math.dist(f["c"], old["c"]) + 0.02 * abs(f["a"] - old["a"]) ** 0.5
                if d < bd:
                    best, bd = j, d
            return best

        for name in ("fixed", "load"):
            new = set()
            for i in getattr(st, name):
                old = st.sig.get(i)
                j = match(old) if old else None
                if j is not None:
                    new.add(j)
            setattr(st, name, new)
        st.sig = {i: faces[i] for i in st.fixed | st.load}

    # ------------------------------------------------------------------ Rechnen
    def solve(self):
        st = self.st
        if st is None or self.runner.busy:
            return
        if not (st.fixed and st.load):
            if not st.fixed and not st.load:
                QMessageBox.information(self, "FEM", t("Bitte zuerst die Einspannung (📌) und die Kraftfläche (➜) "
                                          "im 3D-Bild anklicken.",
                                                       "Please click the fixed faces (📌) and the load faces (➜) in "
                                                       "the 3D view first."))
            else:
                fehlt = (t("die Kraftfläche (➜).", "the load faces (➜).") if st.fixed
                         else t("die Einspannung (📌).", "the fixed faces (📌)."))
                QMessageBox.information(self, "FEM", t("Es fehlt noch ", "Still missing: ") + fehlt)
            return
        self._ensure_faces(self._solve_now)

    def _solve_now(self):
        st, model, fc = self.st, self._model(), self._freecad()
        if not (st.fixed and st.load):
            QMessageBox.information(self, "FEM", t("Die gewählten Flächen gibt es im geänderten Modell nicht mehr. "
                                      "Bitte Einspannung und Kraftfläche neu wählen.",
                                                   "The selected faces no longer exist in the changed model. "
                                                   "Please choose fixed faces and load faces again."))
            return
        self._pick(None, quiet=True)
        fcstd = self.runner.work / f"fem_{self.key}.FCStd"
        fcstd.unlink(missing_ok=True)
        self._solve_step = str(model.step_path)
        self.runner.solve(fc, model.step_path, self.key, st.fixed, st.load, self.force.value(), self._direction(),
                          WERKSTOFFE[self.mat.currentIndex()], NETZE[self.mesh.currentIndex()][1], fcstd)

    def _on_started(self, mode: str):
        self.b_run.setEnabled(False)
        self.b_cancel.show()
        if mode == "faces":
            self.win._status(t("FEM: Flächen werden vorbereitet …", "FEM: preparing faces …"), 0)
        else:
            self.result.setText(t("⏳ Netz erzeugen und rechnen … (je nach Teil und Netz einige Sekunden bis Minuten)",
                                  "⏳ Creating the mesh and calculating … (a few seconds to minutes, depending on "
                                  "part and mesh)"))
            self.win.viewer.set_banner(t("FEM: vernetzen und rechnen …", "FEM: meshing and calculating …"), "busy")

    def _on_finished(self, mode: str, ok: bool, msg: str, data):
        self.b_run.setEnabled(True)
        self.b_cancel.hide()
        st = self.st
        if mode == "faces":
            self.win._status("", 1)
            if not ok:
                self._after_faces = None
                self._pick(None, quiet=True)
                QMessageBox.warning(self, "FEM", t("Die Flächen konnten nicht vorbereitet werden:\n\n",
                                                   "The faces could not be prepared:\n\n") + msg)
                return
            faces = json.loads(Path(data).read_text(encoding="utf-8")).get("faces", [])
            if st.faces and (st.fixed or st.load):
                self._rematch(st, faces)
            st.faces, st.faces_path, st.step = faces, Path(data), self._faces_step
            then, self._after_faces = self._after_faces, None
            self._refresh()
            if then:
                then()
            return
        self.win.viewer.set_banner("", "")
        if not ok:
            self.result.setText(t(f"<span style='color:{theme.c('red')}'><b>FEM fehlgeschlagen:</b> {msg}</span>",
                                  f"<span style='color:{theme.c('red')}'><b>FEM failed:</b> {msg}</span>"))
            return
        fcstd = self.runner.work / f"fem_{self.key}.FCStd"
        data["fcstd"] = str(fcstd) if fcstd.exists() else ""
        st.result, st.result_step = data, self._solve_step
        self.rb_vm.setChecked(True)
        self.cb_limit.setChecked(False)
        self.scale.blockSignals(True)
        self.scale.setValue(self._auto_scale(data))
        self.scale.blockSignals(False)
        self.result.setText(self._summary_html(data))
        self._refresh()
        self.win.viewer.load_fem(Path(data["path"]), "vm", self._scale_value(), 0)
        self._update_scale_label()
        self.win._status(t(f"FEM fertig in {data.get('seconds_total', 0):.1f} s",
                           f"FEM finished in {data.get('seconds_total', 0):.1f} s"), 6000)

    # ------------------------------------------------------------------ Ergebnis
    def _auto_scale(self, data) -> int:
        s = data["summary"]
        P = data["P"]
        span = max(max(P[k::3]) - min(P[k::3]) for k in range(3)) if P else 1
        if s["u_max"] <= 0:
            return 0
        want = 0.06 * span / s["u_max"]
        best = 0
        for i, f in enumerate(UEBERHOEHUNG):
            if f <= want:
                best = i
        return best

    def _scale_value(self) -> float:
        return float(UEBERHOEHUNG[self.scale.value()])

    def _quantity(self) -> str:
        return "u" if self.rb_u.isChecked() else "vm"

    def _vmax(self) -> float:
        return WERKSTOFFE[self.mat.currentIndex()].R if self.cb_limit.isChecked() and self.rb_vm.isChecked() else 0.0

    def _update_scale_label(self):
        f = self._scale_value()
        self.scale_label.setText(t("echt", "real") if f == 1 else tausender(f) + t("-fach", "×"))

    def _display_changed(self, *_):
        self._update_scale_label()
        self.cb_limit.setEnabled(self.rb_vm.isChecked())
        st = self.st
        if st and st.result:
            self.win.viewer.set_fem(q=self._quantity(), scale=self._scale_value(), max=self._vmax())

    def safety(self, data) -> tuple[float, str, str]:
        w = WERKSTOFFE[self.mat.currentIndex()]
        smax = data["summary"]["vm_max"]
        S = w.R / smax if smax > 0 else float("inf")
        need = w.sicher
        if S >= need:
            return S, theme.c("green"), t(f"✔ ausreichend (empfohlen S ≥ {de(need, 1)})",
                                          f"✔ sufficient (recommended S ≥ {de(need, 1)})")
        if S >= 1:
            return S, theme.c("orange"), t(f"⚠ knapp – empfohlen S ≥ {de(need, 1)}",
                                           f"⚠ tight – recommended S ≥ {de(need, 1)}")
        return S, theme.c("red"), t("✖ das Teil versagt (bleibende Verformung oder Bruch)",
                                    "✖ the part fails (permanent deformation or breakage)")

    def _summary_html(self, data) -> str:
        s = data["summary"]
        w = WERKSTOFFE[self.mat.currentIndex()]
        S, col, verdict = self.safety(data)
        x, y, z = s["vm_max_at"]
        p99 = s.get("vm_p99", 0)
        peak = ""
        if p99 and s["vm_max"] > 1.6 * p99:
            peak = (t(f"<br><i>Die Spitze ist viel höher als im Rest des Teils (99 % der Knoten liegen unter "
                      f"{de(p99)} N/mm²) – an scharfen Innenecken und direkt an der Einspannung überschätzt FEM die "
                      f"Spannung (Singularität). Eine Rundung an der Ecke hilft auch dem echten Teil.</i>",
                      "<br><i>The peak is much higher than in the rest of the part (99 % of the nodes are below "
                      f"{de(p99)} N/mm²) – at sharp inside corners and right at the fixed faces FEM overestimates "
                      "the stress (singularity). A fillet at the corner also helps the real part.</i>"))
        nodes = tausender(s['nodes'])
        elems = tausender(s['elements'])
        return (t(f"<b>Größte Vergleichsspannung</b> σ<sub>v,max</sub> = <b>{de(s['vm_max'])} N/mm²</b> "
                  f"(● im Bild, bei x = {de(x, 1)}, y = {de(y, 1)}, z = {de(z, 1)} mm)<br>"
                  f"<b>Größte Verschiebung</b> u<sub>max</sub> = <b>{de(s['u_max'], 3)} mm</b><br>"
                  f"<b>Sicherheit</b> S = {w.R_name} / σ<sub>v,max</sub> = {de(w.R, 0)} / {de(s['vm_max'])} = "
                  f"<b style='color:{col}'>{de(S, 1) if S < 1000 else '> 1000'}</b> "
                  f"<span style='color:{col}'>{verdict}</span><br>"
                  f"<span style='color:{theme.c('muted2')}'>Werkstoff {w.name} · Kraft {de(self.force.value(), 1)} N · "
                  f"Masse {de(s.get('mass_g', 0), 1)} g · Netz {nodes} Knoten, {elems} Elemente "
                  f"(Größe {de(s['element_size'], 1)} mm) · {de(data.get('seconds_total', s['seconds']), 1)} s</span>",
                  f"<b>Largest equivalent stress</b> σ<sub>v,max</sub> = <b>{de(s['vm_max'])} N/mm²</b> (● in the "
                  f"picture, at x = {de(x, 1)}, y = {de(y, 1)}, z = {de(z, 1)} mm)<br><b>Largest displacement</b> "
                  f"u<sub>max</sub> = <b>{de(s['u_max'], 3)} mm</b><br><b>Safety factor</b> S = {w.R_name} / "
                  f"σ<sub>v,max</sub> = {de(w.R, 0)} / {de(s['vm_max'])} = <b "
                  f"style='color:{col}'>{de(S, 1) if S < 1000 else '> 1000'}</b> <span "
                  f"style='color:{col}'>{verdict}</span><br><span style='color:{theme.c('muted2')}'>Material "
                  f"{w.name} · force {de(self.force.value(), 1)} N · mass {de(s.get('mass_g', 0), 1)} g · mesh "
                  f"{nodes} nodes, {elems} elements (size {de(s['element_size'], 1)} mm) · "
                  f"{de(data.get('seconds_total', s['seconds']), 1)} s</span>")
                + peak)

    def show_model(self):
        self._pick(None, quiet=True)
        self.win.viewer.show_model()

    def report_text(self) -> str:
        st = self.st
        if not st or not st.result:
            return ""
        s = st.result["summary"]
        w = WERKSTOFFE[self.mat.currentIndex()]
        S, _, verdict = self.safety(st.result)
        richt = self.dir.currentText()
        return (t(f"Ich habe mein Bauteil mit FEM (FreeCAD, CalculiX) berechnet:\n"
                  f"- Werkstoff: {w.name} (E = {w.E:g} N/mm², {w.R_name} ≈ {w.R:g} N/mm²)\n"
                  f"- Einspannung: {len(st.fixed)} Fläche(n), Kraft {self.force.value():g} N auf {len(st.load)} "
                  f"Fläche(n), Richtung: {richt}\n"
                  f"- Größte Vergleichsspannung (von Mises): {s['vm_max']:.2f} N/mm² bei "
                  f"x = {s['vm_max_at'][0]:.1f}, y = {s['vm_max_at'][1]:.1f}, z = {s['vm_max_at'][2]:.1f} mm\n"
                  f"- Größte Verschiebung: {s['u_max']:.4f} mm\n"
                  f"- Sicherheit S = {S:.2f} ({verdict})\n\n"
                  f"Erkläre mir das Ergebnis kurz. Wie kann ich die Konstruktion verbessern, damit sie stabiler wird "
                  f"(oder Material spart), ohne die Funktion zu verändern? Gib danach den vollständigen geänderten "
                  f"Code aus.",
                  f"I have analysed my part with FEM (FreeCAD, CalculiX):\n- Material: {w.name} (E = {w.E:g} "
                  f"N/mm², {w.R_name} ≈ {w.R:g} N/mm²)\n- Fixed: {len(st.fixed)} face(s), force "
                  f"{self.force.value():g} N on {len(st.load)} face(s), direction: {richt}\n- Largest equivalent "
                  f"stress (von Mises): {s['vm_max']:.2f} N/mm² at x = {s['vm_max_at'][0]:.1f}, y = "
                  f"{s['vm_max_at'][1]:.1f}, z = {s['vm_max_at'][2]:.1f} mm\n- Largest displacement: "
                  f"{s['u_max']:.4f} mm\n- Safety factor S = {S:.2f} ({verdict})\n\nExplain the result to me "
                  "briefly. How can I improve the design so that it becomes stronger (or saves material) without "
                  "changing what it does? Then give me the complete changed code."))

    def send_to_chat(self):
        text = self.report_text()
        if text:
            self.win.send_text(text)

    def open_in_freecad(self):
        st, fc = self.st, self._freecad()
        if not (st and st.result and st.result.get("fcstd") and fc and fc.gui):
            return
        src = Path(st.result["fcstd"])
        if not src.exists():
            return
        target_dir = self.win.work_dir / "FEM"
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / f"fem_{time.strftime('%Y%m%d-%H%M%S')}.FCStd"
        shutil.copyfile(src, target)
        if IS_WIN:
            subprocess.Popen([fc.gui, str(target)], creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
        else:
            subprocess.Popen([fc.gui, str(target)], start_new_session=True)
        self.win._status(t(f"FreeCAD wird geöffnet: {target}", f"Opening FreeCAD: {target}"), 6000)
