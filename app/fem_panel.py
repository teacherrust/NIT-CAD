"""Reiter „FEM“: Flächen wählen, Kraft und Werkstoff einstellen, rechnen, Ergebnis anzeigen (Oberstufe)."""
from __future__ import annotations

import copy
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
from fem import (ANALYSEN, FEM_MODES, KUEHLUNGEN, LASTEN_MAX, NETZE, RICHTUNGEN, WAERMEARTEN, WERKSTOFFE, Aufgabe,
                 FemRunner, Last)
from sprache import dezimal, t, tausender

UEBERHOEHUNG = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000]


@dataclass
class FemState:
    step: str = ""                       # STEP-Datei, zu der die Flächen gehören
    faces: list = field(default_factory=list)
    faces_path: Path | None = None
    fixed: set = field(default_factory=set)
    kraefte: list = field(default_factory=lambda: [Last(50.0)])
    waerme: list = field(default_factory=lambda: [Last(60.0)])
    sig: dict = field(default_factory=dict)    # Flächennummer → Merkmale (zum Wiederfinden nach Änderungen)
    result: dict | None = None
    result_step: str = ""

    def gewaehlt(self) -> set:
        return self.fixed.union(*(x.flaechen for x in self.kraefte + self.waerme))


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
        self._nr = 0                    # welche Kraft bzw. Wärmequelle gerade eingestellt wird
        self._build()
        win.viewer.face_clicked.connect(self._on_face)

    # ------------------------------------------------------------------ Oberfläche
    def _build(self):
        self.stack = QStackedWidget()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.stack)

        off = QLabel(t("<p style='font-size:13px'><b>FEM – Festigkeit, Schwingung und Wärme berechnen</b></p>"
                       "<p>FEM gibt es in den Reitern <b>FreeCAD</b> und <b>SolidCraft</b>, weil dort echte Flächen "
                       "entstehen (STEP). Gerechnet wird mit FreeCAD (Gmsh und CalculiX).</p>"
                       "<p>PythonSCAD liefert nur ein Dreiecksnetz zum Drucken – das reicht für FEM nicht.</p>",
                       "<p style='font-size:13px'><b>FEM – strength, vibration and heat</b></p><p>FEM is available in the "
                       "<b>FreeCAD</b> and <b>SolidCraft</b> tabs, because they create real faces (STEP). FreeCAD "
                       "does the calculation (Gmsh and CalculiX).</p><p>PythonSCAD only gives you a "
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
        head = QLabel(t("<b>Bauteil berechnen (FEM)</b> – hält es, wie schwingt es, wie warm wird es? "
                        "<a href='guide:fem'>Anleitung FEM</a>",
                        "<b>Calculate the part (FEM)</b> – will it hold, how does it vibrate, how warm does it get? "
                        "<a href='guide:fem'>FEM guide</a>"))
        head.setWordWrap(True)
        head.linkActivated.connect(lambda _: self.win.show_guide("fem"))
        g.addWidget(head, r, 0, 1, 4)
        r += 1

        g.addWidget(QLabel(t("Berechnung:", "Calculate:")), r, 0)
        self.art = QComboBox()
        for text, _ in ANALYSEN:
            self.art.addItem(text)
        self.art.currentIndexChanged.connect(self._analysis_changed)
        g.addWidget(self.art, r, 1, 1, 3)
        r += 1

        self.l_faces = QLabel()
        g.addWidget(self.l_faces, r, 0)
        self.b_fix = QPushButton(t("📌 Einspannung wählen", "📌 Choose fixed faces"))
        self.b_fix.setToolTip(t("Im 3D-Bild die Flächen anklicken, an denen das Teil festgehalten wird (blau).",
                                "In the 3D view, click the faces where the part is held in place (blue)."))
        self.b_load = QPushButton()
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
        self.sel_label.setWordWrap(True)
        theme.style(self.sel_label, "color:$muted")
        g.addWidget(self.sel_label, r, 1, 1, 3)
        r += 1

        self.l_load = QLabel()
        g.addWidget(self.l_load, r, 0)
        self.load_row = QWidget()
        ll = QHBoxLayout(self.load_row)
        ll.setContentsMargins(0, 0, 0, 0)
        self.which = QComboBox()
        self.which.currentIndexChanged.connect(self._load_chosen)
        self.b_add, self.b_del = QPushButton("＋"), QPushButton("－")
        self.b_add.clicked.connect(self._add_load)
        self.b_del.clicked.connect(self._del_load)
        for b in (self.b_add, self.b_del):
            b.setFixedWidth(30)
        self.force = QDoubleSpinBox()
        self.force.valueChanged.connect(self._load_edited)
        self.dir = QComboBox()
        self.dir.currentIndexChanged.connect(self._load_edited)
        ll.addWidget(self.which)
        ll.addWidget(self.b_add)
        ll.addWidget(self.b_del)
        ll.addWidget(self.force)
        ll.addWidget(self.dir, 1)
        g.addWidget(self.load_row, r, 1, 1, 3)
        r += 1

        self.l_cool = QLabel(t("Umgebung:", "Surroundings:"))
        g.addWidget(self.l_cool, r, 0)
        self.cool_row = QWidget()
        cl = QHBoxLayout(self.cool_row)
        cl.setContentsMargins(0, 0, 0, 0)
        self.ambient = QDoubleSpinBox()
        self.ambient.setRange(-50, 200)
        self.ambient.setDecimals(0)
        self.ambient.setValue(20)
        self.ambient.setSuffix(" °C")
        self.ambient.valueChanged.connect(self._changed)
        self.cool = QComboBox()
        for text, _ in KUEHLUNGEN:
            self.cool.addItem(text)
        self.cool.setToolTip(t("Kühlt alle Flächen, die weder warm noch eingespannt sind.",
                               "Cools all faces that are neither warm nor fixed."))
        self.cool.currentIndexChanged.connect(self._changed)
        cl.addWidget(self.ambient)
        cl.addWidget(QLabel(t("  Kühlung:", "  Cooling:")))
        cl.addWidget(self.cool, 1)
        g.addWidget(self.cool_row, r, 1, 1, 3)
        r += 1

        self.l_mat = QLabel()
        g.addWidget(self.l_mat, r, 0)
        self.mat = QComboBox()
        for w in WERKSTOFFE:
            self.mat.addItem(w.name)
        self.mat.currentIndexChanged.connect(self._material_changed)
        self.mat_label = QLabel()
        theme.style(self.mat_label, "color:$muted")
        self.mat_label.setWordWrap(True)
        g.addWidget(self.mat, r, 1)
        g.addWidget(self.mat_label, r, 2, 1, 2)
        r += 1

        self.l_mesh = QLabel()
        g.addWidget(self.l_mesh, r, 0)
        self.mesh = QComboBox()
        for text, _ in NETZE:
            self.mesh.addItem(text)
        self.mesh.setCurrentIndex(1)
        self.mesh.currentIndexChanged.connect(self._changed)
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
        self.rb_t = QRadioButton(t("Temperatur", "Temperature"))
        self.rb_vm.setChecked(True)
        grp = QButtonGroup(self)
        for b in (self.rb_t, self.rb_vm, self.rb_u):
            grp.addButton(b)
            b.toggled.connect(lambda on: on and self._display_changed())
        self.cb_limit = QCheckBox()
        self.apply_colors()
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
        self.modes = QComboBox()
        self.modes.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.modes.setToolTip(t("Welche Eigenform das 3D-Bild zeigt", "Which mode the 3D view shows"))
        self.modes.currentIndexChanged.connect(self._display_changed)
        self.cb_play = QCheckBox(t("Schwingung bewegen", "Animate the vibration"))
        self.cb_play.setChecked(True)
        self.cb_play.toggled.connect(self._display_changed)
        self.scale_title = QLabel(t("  Überhöhung:", "  Exaggeration:"))
        sl.addWidget(QLabel(t("Anzeige:", "Show:")))
        for b in (self.rb_t, self.rb_vm, self.rb_u, self.cb_limit, self.modes, self.cb_play, self.scale_title):
            sl.addWidget(b)
        sl.addWidget(self.scale, 1)
        sl.addWidget(self.scale_label)
        sl.addStretch(0)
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
        self._analysis_changed()

    # ------------------------------------------------------------------ Zustand
    @property
    def st(self) -> FemState | None:
        return self.states.get(self.key)

    @property
    def analyse(self) -> str:
        return ANALYSEN[self.art.currentIndex()][1]

    def _lasten(self) -> list:
        """Kräfte oder Wärmequellen der gewählten Berechnung (Eigenfrequenzen: keine)."""
        st = self.st
        return [] if st is None else {"static": st.kraefte, "thermal": st.waerme}.get(self.analyse, [])

    def aufgabe(self) -> Aufgabe:
        st = self.st
        return Aufgabe(self.analyse, st.fixed, st.kraefte, st.waerme, self.ambient.value(),
                       KUEHLUNGEN[self.cool.currentIndex()][1], WERKSTOFFE[self.mat.currentIndex()],
                       NETZE[self.mesh.currentIndex()][1])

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
        self._fill_loads()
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
            self.win.viewer.load_fem(Path(st.result["path"]), **self._view_opts())
        elif model and st.faces_path and st.step == str(model.step_path) and st.faces_path.exists():
            self.win.viewer.load_faces(st.faces_path, st.fixed, self._marks())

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
        nf, lasten = len(st.fixed), self._lasten()
        nl = len({i for x in lasten for i in x.flaechen})
        teile = [t(f"<span style='color:{theme.c('blue')}'>■</span> Einspannung: {nf} Fläche{'n' if nf != 1 else ''}",
                   f"<span style='color:{theme.c('blue')}'>■</span> Fixed: {nf} face{'s' if nf != 1 else ''}")]
        if lasten:
            name = t("Kraft", "Load") if self.analyse == "static" else t("Wärme", "Heat")
            teile.append(f"<span style='color:{theme.c('red2')}'>■</span> {name}: {nl} "
                         + t(f"Fläche{'n' if nl != 1 else ''}", f"face{'s' if nl != 1 else ''}"))
        elif not nf:
            teile.append(t("<i>ohne Einspannung schwingt das Teil frei schwebend</i>",
                           "<i>without fixed faces the part vibrates floating freely</i>"))
        txt = " &nbsp; ".join(teile)
        if (nf or nl) and model and not fresh:
            txt += t(" &nbsp;<i>(Modell geändert – wird beim Rechnen neu zugeordnet)</i>",
                     " &nbsp;<i>(model changed – will be matched again when calculating)</i>")
        self.sel_label.setText(txt)
        has_res = bool(st.result and model and st.result_step == str(model.step_path))
        self.show_row.setEnabled(has_res)
        self.b_chat.setEnabled(has_res)
        self._show_controls(st.result if has_res else None)
        self.b_fc.setEnabled(has_res and bool(st.result.get("fcstd")) and bool(self._freecad() and self._freecad().gui))
        if not has_res:
            if not self._freecad():
                self.result.setText(t("<b>FreeCAD fehlt.</b> FEM rechnet mit FreeCAD – bitte installieren oder über "
                                      "❓ Hilfe → CAD-Programme als portable Version laden.",
                                      "<b>FreeCAD is missing.</b> FEM uses FreeCAD for the calculation – please "
                                      "install it or download it as a portable version under ❓ Help → CAD programs."))
            elif not model:
                self.result.setText(t("Zuerst ein Modell berechnen (▶ Berechnen). ", "Build a model first (▶ Build). ")
                                    + self._hint())
            else:
                self.result.setText(self._hint())

    def _hint(self) -> str:
        return {
            "static": t("Einspannung (blau) und Kraftfläche (rot) im 3D-Bild anklicken, Kraft und Werkstoff einstellen, "
                        "dann „▶ FEM berechnen“. Weitere Kräfte: ＋.",
                        "Click the fixed faces (blue) and the load faces (red) in the 3D view, set force and material, "
                        "then press “▶ Calculate FEM”. More forces: ＋."),
            "modal": t("Einspannung (blau) im 3D-Bild anklicken und Werkstoff einstellen, dann „▶ FEM berechnen“. "
                       "NIT-CAD sucht die Frequenzen, bei denen das Teil von selbst schwingt.",
                       "Click the fixed faces (blue) in the 3D view and set the material, then press “▶ Calculate FEM”. "
                       "NIT-CAD looks for the frequencies at which the part vibrates by itself."),
            "thermal": t("Warme Fläche (rot) im 3D-Bild anklicken, Temperatur oder Heizleistung einstellen, dann "
                         "„▶ FEM berechnen“. Weitere warme oder kalte Flächen: ＋. Mit Einspannung (blau) kommen auch die "
                         "Wärmespannungen heraus.",
                         "Click the warm face (red) in the 3D view, set its temperature or heating power, then press "
                         "“▶ Calculate FEM”. More warm or cold faces: ＋. With fixed faces (blue) you also get the "
                         "thermal stresses."),
        }[self.analyse]

    def _show_controls(self, result):
        """Nur die Anzeige-Knöpfe zeigen, zu denen es ein Ergebnis gibt."""
        art = result["summary"]["kind"] if result else self.analyse
        stress = art == "static" or bool(result and "vm_max" in result["summary"])
        self.rb_t.setVisible(art == "thermal" and stress)
        for w in (self.rb_vm, self.rb_u, self.cb_limit, self.scale_title, self.scale, self.scale_label):
            w.setVisible(stress)
        for w in (self.modes, self.cb_play):
            w.setVisible(art == "modal")

    # ------------------------------------------------------------------ Berechnungsart, Kräfte und Wärmequellen
    def _analysis_changed(self, *_):
        art = self.analyse
        self._pick(None, quiet=True)
        for w in (self.b_load, self.l_load, self.load_row):
            w.setVisible(art != "modal")
        for w in (self.l_cool, self.cool_row):
            w.setVisible(art == "thermal")
        if art == "thermal":
            self.b_load.setText(t("🔥 Wärmefläche wählen", "🔥 Choose heat faces"))
            self.b_load.setToolTip(t("Im 3D-Bild die Flächen anklicken, die eine feste Temperatur haben oder beheizt "
                                     "werden (rot).",
                                     "In the 3D view, click the faces that have a fixed temperature or are heated "
                                     "(red)."))
        else:
            self.b_load.setText(t("➜ Kraftfläche wählen", "➜ Choose load faces"))
            self.b_load.setToolTip(t("Im 3D-Bild die Flächen anklicken, auf die die Kraft wirkt (rot).",
                                     "In the 3D view, click the faces on which the force acts (red)."))
        zeilen = [(self.l_faces, t("Flächen:", "Faces:"))]
        if art != "modal":
            zeilen.append((self.l_load, t("Kraft:", "Force:") if art == "static" else t("Wärme:", "Heat:")))
        zeilen += [(self.l_mat, t("Werkstoff:", "Material:")), (self.l_mesh, t("Netz:", "Mesh:"))]
        for nr, (label, text) in enumerate(zeilen, 1):
            label.setText(f"<b>{nr}</b> {text}")
        self.dir.blockSignals(True)
        self.dir.clear()
        self.dir.addItems([z[0] for z in (WAERMEARTEN if art == "thermal" else RICHTUNGEN)])
        self.dir.blockSignals(False)
        self._nr = 0
        self._update_mat_label()
        self._fill_loads()
        self._changed()

    def _fill_loads(self):
        """Auswahl „Kraft 1, Kraft 2 …“ und die Werte der gewählten Kraft anzeigen."""
        lasten = self._lasten()
        if not lasten:
            return
        self._nr = min(self._nr, len(lasten) - 1)
        x, warm = lasten[self._nr], self.analyse == "thermal"
        for w in (self.which, self.force, self.dir):
            w.blockSignals(True)
        self.which.clear()
        name = t("Wärme", "Heat") if warm else t("Kraft", "Force")
        self.which.addItems([f"{name} {i + 1}" for i in range(len(lasten))])
        self.which.setCurrentIndex(self._nr)
        self.dir.setCurrentIndex(x.art)
        einheit = WAERMEARTEN[x.art][2] if warm else " N"
        self.force.setRange(-200 if einheit == " °C" else 0.01, 1500 if einheit == " °C" else 1e7)
        self.force.setDecimals(1)
        self.force.setSuffix(einheit)
        self.force.setToolTip(t("Temperatur bzw. Wärme, die jede Sekunde in das Teil fließt (1 W = 1 J/s)",
                                "Temperature, or the heat that flows into the part every second (1 W = 1 J/s)") if warm else
                              t("1 N ≈ Gewichtskraft von 100 g, 10 N ≈ 1 kg", "1 N ≈ weight of 100 g, 10 N ≈ 1 kg"))
        self.force.setValue(x.wert)
        for w in (self.which, self.force, self.dir):
            w.blockSignals(False)
        self.b_add.setEnabled(len(lasten) < LASTEN_MAX)
        self.b_del.setEnabled(len(lasten) > 1)
        self.b_add.setToolTip(t(f"Weitere {name} hinzufügen", f"Add another {name.lower()}"))
        self.b_del.setToolTip(t(f"{name} {self._nr + 1} entfernen", f"Remove {name.lower()} {self._nr + 1}"))

    def _load_chosen(self, i: int):
        self._nr = max(i, 0)
        self._fill_loads()
        self._update_marks()

    def _add_load(self):
        lasten = self._lasten()
        if len(lasten) >= LASTEN_MAX:
            return
        warm = self.analyse == "thermal"
        lasten.append(Last(20.0 if warm else 50.0))
        self._nr = len(lasten) - 1
        self._fill_loads()
        self._changed()
        if self._model() and self._freecad():
            self._pick("load")          # gleich die Flächen für die neue Kraft anklicken

    def _del_load(self):
        lasten = self._lasten()
        if len(lasten) > 1:
            lasten.pop(self._nr)
            self._fill_loads()
            self._changed()

    def _load_edited(self, *_):
        lasten = self._lasten()
        if not lasten:
            return
        x = lasten[self._nr]
        art_neu = self.dir.currentIndex() != x.art
        x.wert, x.art = self.force.value(), max(self.dir.currentIndex(), 0)
        if art_neu and self.analyse == "thermal":        # °C ↔ W: anderer Bereich, sinnvoller Startwert
            x.wert = 5.0 if WAERMEARTEN[x.art][1] == "power" else 60.0
            self._fill_loads()
        self._changed()

    def _marks(self) -> list:
        """Pfeile und Beschriftung für die 3D-Ansicht."""
        lasten, warm = self._lasten(), self.analyse == "thermal"
        out = []
        for i, x in enumerate(lasten):
            label = (de(x.wert, 0 if x.wert == round(x.wert) else 1) + WAERMEARTEN[x.art][2] if warm
                     else f"F{i + 1}" if len(lasten) > 1 else "")
            out.append({"faces": sorted(x.flaechen), "dir": None if warm else RICHTUNGEN[x.art][1], "label": label,
                        "arrow": not warm, "active": i == self._nr})
        return out

    def _update_marks(self):
        st = self.st
        if st and st.faces:
            self.win.viewer.set_face_states(st.fixed, self._marks())

    def _changed(self, *_):
        """Eine Einstellung wurde geändert: Das alte Ergebnis gilt nicht mehr."""
        st = self.st
        if st is None:
            return
        hatte = st.result is not None
        st.result = None
        self._refresh()
        if hatte and self.active:
            self._show_current()        # statt des alten Farbbilds wieder die Flächen mit den Pfeilen
        else:
            self._update_marks()

    def apply_colors(self):
        """Farbskala gewechselt (Optionen → FEM-Farben): Was heißt jetzt „Festigkeit erreicht“?"""
        gelb = self.win.cfg.get("fem_farben") == "viridis"
        self.cb_limit.setText(t("gelb = Festigkeit erreicht", "yellow = strength reached") if gelb else
                              t("rot = Festigkeit erreicht", "red = strength reached"))
        self.cb_limit.setToolTip(
            t("Farbskala endet bei der Festigkeit des Werkstoffs: gelbe Stellen würden versagen.",
              "The colour scale ends at the strength of the material: yellow areas would fail.") if gelb else
            t("Farbskala endet bei der Festigkeit des Werkstoffs: rote Stellen würden versagen.",
              "The colour scale ends at the strength of the material: red areas would fail."))

    def apply_theme(self):
        """Hell/Dunkel umgeschaltet: die farbigen Texte neu schreiben."""
        st = self.st
        if st is None:
            return
        self._refresh()
        model = self._model()
        if st.result and model and st.result_step == str(model.step_path):
            self.result.setText(self._summary_html(st.result))

    def _material_changed(self, *_):
        self._update_mat_label()
        self._changed()

    def _update_mat_label(self):
        w = WERKSTOFFE[self.mat.currentIndex()]
        text = {"static": f"E = {tausender(w.E)} N/mm², {w.R_name} ≈ {w.R:g} N/mm²",
                "modal": t(f"E = {tausender(w.E)} N/mm², Dichte ≈ {tausender(w.rho)} kg/m³",
                           f"E = {tausender(w.E)} N/mm², density ≈ {tausender(w.rho)} kg/m³"),
                "thermal": t(f"Wärmeleitfähigkeit λ ≈ {dezimal(f'{w.k:g}')} W/(m·K)"
                             + (f", weich ab etwa {w.t_weich:g} °C" if w.t_weich else ""),
                             f"thermal conductivity λ ≈ {w.k:g} W/(m·K)"
                             + (f", softens at about {w.t_weich:g} °C" if w.t_weich else ""))}[self.analyse]
        self.mat_label.setText(text)
        self.mat_label.setToolTip(w.hinweis)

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
        self.win.viewer.load_faces(st.faces_path, st.fixed, self._marks())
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
        lasten = self._lasten()
        if mode == "fixed":
            mine = st.fixed
            # eine eingespannte Fläche kann keine Kraft aufnehmen, warm sein kann sie aber
            others = [x.flaechen for x in st.kraefte]
        elif lasten:
            mine = lasten[self._nr].flaechen
            # mehrere Kräfte auf einer Fläche sind erlaubt (schräge Kraft), mehrere Temperaturen nicht
            others = [st.fixed] if self.analyse == "static" else [x.flaechen for x in lasten if x.flaechen is not mine]
        else:
            return
        if face in mine:
            mine.discard(face)
        else:
            mine.add(face)
            for o in others:
                o.discard(face)
            st.sig[face] = st.faces[face]
        self.win.viewer.set_face_states(st.fixed, self._marks())
        st.result = None
        self._refresh()

    def _clear_selection(self):
        st = self.st
        if st is None:
            return
        st.fixed.clear()
        for x in self._lasten():
            x.flaechen.clear()
        st.result = None
        self.win.viewer.set_face_states((), self._marks())
        self._refresh()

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

        neu = {i: match(st.sig[i]) for i in st.gewaehlt() if i in st.sig}

        def uebertragen(alt: set) -> set:
            return {neu[i] for i in alt if neu.get(i) is not None}
        st.fixed = uebertragen(st.fixed)
        for x in st.kraefte + st.waerme:
            x.flaechen = uebertragen(x.flaechen)
        st.sig = {i: faces[i] for i in st.gewaehlt()}

    # ------------------------------------------------------------------ Rechnen
    def solve(self):
        st = self.st
        if st is None or self.runner.busy:
            return
        fehlt = self.aufgabe().fehlt()
        if fehlt:
            QMessageBox.information(self, "FEM", fehlt)
            return
        self._ensure_faces(self._solve_now)

    def _solve_now(self):
        st, model, fc = self.st, self._model(), self._freecad()
        aufgabe = copy.deepcopy(self.aufgabe())
        if aufgabe.fehlt():
            QMessageBox.information(self, "FEM", t("Die gewählten Flächen gibt es im geänderten Modell nicht mehr. "
                                      "Bitte neu wählen.",
                                                   "The selected faces no longer exist in the changed model. "
                                                   "Please choose them again."))
            return
        self._pick(None, quiet=True)
        fcstd = self.runner.work / f"fem_{self.key}.FCStd"
        fcstd.unlink(missing_ok=True)
        self._solve_step, self._solve_task = str(model.step_path), aufgabe
        self.runner.solve(fc, model.step_path, self.key, aufgabe, fcstd)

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
            if st.faces and st.gewaehlt():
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
        data["aufgabe"] = self._solve_task
        st.result, st.result_step = data, self._solve_step
        art = data["summary"]["kind"]
        for w in (self.rb_t, self.rb_vm, self.rb_u, self.cb_limit, self.scale, self.modes):
            w.blockSignals(True)
        (self.rb_t if art == "thermal" else self.rb_vm).setChecked(True)
        self.cb_limit.setChecked(False)
        self.scale.setValue(self._auto_scale(data))
        self.modes.clear()
        self.modes.addItems([f"{i + 1}: {self._hz(f)}" for i, f in enumerate(data["summary"].get("freqs", []))])
        for w in (self.rb_t, self.rb_vm, self.rb_u, self.cb_limit, self.scale, self.modes):
            w.blockSignals(False)
        self.result.setText(self._summary_html(data))
        self._refresh()
        self._update_scale_label()
        self.cb_limit.setEnabled(self.rb_vm.isChecked())
        self.win.viewer.load_fem(Path(data["path"]), **self._view_opts())
        self.win._status(t(f"FEM fertig in {data.get('seconds_total', 0):.1f} s",
                           f"FEM finished in {data.get('seconds_total', 0):.1f} s"), 6000)

    # ------------------------------------------------------------------ Ergebnis
    def _auto_scale(self, data) -> int:
        s = data["summary"]
        P = data["P"]
        span = max(max(P[k::3]) - min(P[k::3]) for k in range(3)) if P else 1
        if s.get("u_max", 0) <= 0:
            return 0
        want = 0.06 * span / s["u_max"]
        best = 0
        for i, f in enumerate(UEBERHOEHUNG):
            if f <= want:
                best = i
        return best

    def _scale_value(self) -> float:
        return float(UEBERHOEHUNG[self.scale.value()])

    def _view_opts(self) -> dict:
        """Was die 3D-Ansicht vom Ergebnis zeigt."""
        if self.st.result["summary"]["kind"] == "modal":
            return {"q": "mode", "mode": max(self.modes.currentIndex(), 0), "play": self.cb_play.isChecked()}
        q = "t" if self.rb_t.isChecked() else "u" if self.rb_u.isChecked() else "vm"
        grenze = self.st.result["aufgabe"].werkstoff.R if q == "vm" and self.cb_limit.isChecked() else 0.0
        return {"q": q, "scale": self._scale_value() if "vm_max" in self.st.result["summary"] else 1.0, "max": grenze}

    @staticmethod
    def _hz(f: float) -> str:
        return (tausender(f) if f >= 1000 else de(f, 1 if f < 100 else 0)) + " Hz"

    def _update_scale_label(self):
        f = self._scale_value()
        self.scale_label.setText(t("echt", "real") if f == 1 else tausender(f) + t("-fach", "×"))

    def _display_changed(self, *_):
        self._update_scale_label()
        self.cb_limit.setEnabled(self.rb_vm.isChecked())
        st = self.st
        if st and st.result:
            self.win.viewer.set_fem(**self._view_opts())

    def safety(self, data) -> tuple[float, str, str]:
        w = data["aufgabe"].werkstoff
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
        s, a = data["summary"], data["aufgabe"]
        teile = {"static": [self._strength_html], "modal": [self._modes_html],
                 "thermal": [self._heat_html] + ([self._strength_html] if "vm_max" in s else [])}[s["kind"]]
        w = a.werkstoff
        info = [t("Werkstoff ", "Material ") + w.name]
        if a.lasten:
            info.append(self._loads_text(a))
        if s["kind"] == "thermal":
            info.append(t(f"Umgebung {de(a.umgebung, 0)} °C", f"surroundings {de(a.umgebung, 0)} °C"))
        nodes, elems, size = tausender(s["nodes"]), tausender(s["elements"]), de(s["element_size"], 1)
        info += [t("Masse ", "mass ") + f"{de(s.get('mass_g', 0), 1)} g",
                 t(f"Netz {nodes} Knoten, {elems} Elemente (Größe {size} mm)",
                   f"mesh {nodes} nodes, {elems} elements (size {size} mm)"),
                 f"{de(data.get('seconds_total', s['seconds']), 1)} s"]
        return ("<br>".join(f(data) for f in teile)
                + f"<br><span style='color:{theme.c('muted2')}'>{' · '.join(info)}</span>"
                + (self._peak_html(s) if "vm_max" in s else ""))

    @staticmethod
    def _loads_text(a) -> str:
        """„Kraft 50 N“, „Kräfte 60 N + 40 N“, „Wärme 80 °C + 5 W“."""
        x = [k for k in a.lasten if k.flaechen]
        if a.analyse == "static":
            werte = " + ".join(f"{de(k.wert, 1)} N" for k in x)
            return (t("Kraft ", "force ") if len(x) == 1 else t("Kräfte ", "forces ")) + werte
        return t("Wärme ", "heat ") + " + ".join(de(k.wert, 1) + WAERMEARTEN[k.art][2] for k in x)

    def _strength_html(self, data) -> str:
        s, w = data["summary"], data["aufgabe"].werkstoff
        S, col, verdict = self.safety(data)
        x, y, z = s["vm_max_at"]
        warm = s["kind"] == "thermal"
        ort = f"x = {de(x, 1)}, y = {de(y, 1)}, z = {de(z, 1)} mm"
        return (t(f"<b>Größte {'Wärmespannung' if warm else 'Vergleichsspannung'}</b> σ<sub>v,max</sub> = "
                  f"<b>{de(s['vm_max'])} N/mm²</b> (● im Bild, bei {ort})<br>"
                  f"<b>Größte Verschiebung</b> u<sub>max</sub> = <b>{de(s['u_max'], 3)} mm</b><br>"
                  f"<b>Sicherheit</b> S = {w.R_name} / σ<sub>v,max</sub>",
                  f"<b>Largest {'thermal' if warm else 'equivalent'} stress</b> σ<sub>v,max</sub> = "
                  f"<b>{de(s['vm_max'])} N/mm²</b> (● in the picture, at {ort})<br>"
                  f"<b>Largest displacement</b> u<sub>max</sub> = <b>{de(s['u_max'], 3)} mm</b><br>"
                  f"<b>Safety factor</b> S = {w.R_name} / σ<sub>v,max</sub>")
                + f" = {de(w.R, 0)} / {de(s['vm_max'])} = "
                  f"<b style='color:{col}'>{de(S, 1) if S < 1000 else '> 1000'}</b> "
                  f"<span style='color:{col}'>{verdict}</span>")

    @staticmethod
    def _peak_html(s) -> str:
        p99 = s.get("vm_p99", 0)
        if not p99 or s["vm_max"] <= 1.6 * p99:
            return ""
        return t(f"<br><i>Die Spitze ist viel höher als im Rest des Teils (99 % der Knoten liegen unter "
                 f"{de(p99)} N/mm²) – an scharfen Innenecken und direkt an der Einspannung überschätzt FEM die "
                 f"Spannung (Singularität). Eine Rundung an der Ecke hilft auch dem echten Teil.</i>",
                 "<br><i>The peak is much higher than in the rest of the part (99 % of the nodes are below "
                 f"{de(p99)} N/mm²) – at sharp inside corners and right at the fixed faces FEM overestimates "
                 "the stress (singularity). A fillet at the corner also helps the real part.</i>")

    def _modes_html(self, data) -> str:
        freqs, a = data["summary"]["freqs"], data["aufgabe"]
        liste = " · ".join(f"{i + 1}: <b>{self._hz(f)}</b>" for i, f in enumerate(freqs))
        upm = tausender(round(freqs[0] * 60, -1 if freqs[0] < 100 else -2))
        lage = (t("eingespannt", "held at the fixed faces") if a.fixed else t("frei schwebend", "floating freely"))
        return t(f"<b>Eigenfrequenzen</b> ({lage}): {liste}<br>"
                 f"So schwingt das Teil nach einem Stoß von selbst. Wird es im gleichen Takt angeregt, schaukelt es sich "
                 f"auf (<b>Resonanz</b>) – bei der ersten zum Beispiel durch einen Motor mit etwa {upm} Umdrehungen pro "
                 f"Minute.",
                 f"<b>Natural frequencies</b> ({lage}): {liste}<br>"
                 "This is how the part vibrates by itself after a knock. If something drives it at the same rate, the "
                 f"vibration builds up (<b>resonance</b>) – for the first one, for example, a motor running at about "
                 f"{upm} revolutions per minute.")

    def heat_verdict(self, data) -> tuple[str, str]:
        """(Farbe, Text): Bleibt der Werkstoff bei der höchsten Temperatur fest? Leer bei Metall und Holz."""
        w, heiss = data["aufgabe"].werkstoff, data["summary"]["t_max"]
        if not w.t_weich:
            return "", ""
        grenze = f"{w.t_weich:g} °C"
        if heiss >= w.t_weich:
            return "red", t(f"✖ zu heiß: {w.name} wird ab etwa {grenze} weich",
                            f"✖ too hot: {w.name} softens at about {grenze}")
        if heiss >= w.t_weich - 10:
            return "orange", t(f"⚠ knapp: {w.name} wird ab etwa {grenze} weich",
                               f"⚠ tight: {w.name} softens at about {grenze}")
        return "green", t(f"✔ {w.name} bleibt fest (weich ab etwa {grenze})",
                          f"✔ {w.name} stays firm (softens at about {grenze})")

    def _heat_html(self, data) -> str:
        s = data["summary"]
        x, y, z = s["t_max_at"]
        col, verdict = self.heat_verdict(data)
        return (t(f"<b>Höchste Temperatur</b> <b>{de(s['t_max'], 1)} °C</b> (bei x = {de(x, 1)}, y = {de(y, 1)}, "
                  f"z = {de(z, 1)} mm), <b>niedrigste</b> {de(s['t_min'], 1)} °C",
                  f"<b>Highest temperature</b> <b>{de(s['t_max'], 1)} °C</b> (at x = {de(x, 1)}, y = {de(y, 1)}, "
                  f"z = {de(z, 1)} mm), <b>lowest</b> {de(s['t_min'], 1)} °C")
                + (f"<br><span style='color:{theme.c(col)}'>{verdict}</span>" if verdict else ""))

    def show_model(self):
        self._pick(None, quiet=True)
        self.win.viewer.show_model()

    def report_text(self) -> str:
        """Zusammenfassung für den KI-Chat."""
        st = self.st
        if not st or not st.result:
            return ""
        s, a = st.result["summary"], st.result["aufgabe"]
        w, art = a.werkstoff, s["kind"]
        z = [t("Ich habe mein Bauteil mit FEM (FreeCAD, CalculiX) berechnet:",
               "I have analysed my part with FEM (FreeCAD, CalculiX):"),
             t(f"- Werkstoff: {w.name} (E = {w.E:g} N/mm², {w.R_name} ≈ {w.R:g} N/mm²)",
               f"- Material: {w.name} (E = {w.E:g} N/mm², {w.R_name} ≈ {w.R:g} N/mm²)"),
             t(f"- Einspannung: {len(a.fixed)} Fläche(n)", f"- Fixed: {len(a.fixed)} face(s)")]
        for x in a.lasten:
            if x.flaechen and art == "static":
                z.append(t(f"- Kraft {x.wert:g} N auf {len(x.flaechen)} Fläche(n), Richtung: {RICHTUNGEN[x.art][0]}",
                           f"- Force {x.wert:g} N on {len(x.flaechen)} face(s), direction: {RICHTUNGEN[x.art][0]}"))
            elif x.flaechen:
                name, _, einheit = WAERMEARTEN[x.art]
                z.append(t(f"- Wärme: {name} {x.wert:g}{einheit} an {len(x.flaechen)} Fläche(n)",
                           f"- Heat: {name} {x.wert:g}{einheit} on {len(x.flaechen)} face(s)"))
        if art == "thermal":
            z.append(t(f"- Umgebung {a.umgebung:g} °C, Kühlung der übrigen Flächen: {a.kuehlung:g} W/(m²K)",
                       f"- Surroundings {a.umgebung:g} °C, cooling of the other faces: {a.kuehlung:g} W/(m²K)"))
            urteil = self.heat_verdict(st.result)[1]
            z.append(t(f"- Temperatur: {s['t_min']:.1f} bis {s['t_max']:.1f} °C",
                       f"- Temperature: {s['t_min']:.1f} to {s['t_max']:.1f} °C") + (f" ({urteil})" if urteil else ""))
        if art == "modal":
            z.append(t("- Eigenfrequenzen: ", "- Natural frequencies: ") + ", ".join(f"{f:.1f} Hz" for f in s["freqs"]))
        if "vm_max" in s:
            S, _, verdict = self.safety(st.result)
            ort = "x = {:.1f}, y = {:.1f}, z = {:.1f} mm".format(*s["vm_max_at"])
            z += [t(f"- Größte Vergleichsspannung (von Mises): {s['vm_max']:.2f} N/mm² bei {ort}",
                    f"- Largest equivalent stress (von Mises): {s['vm_max']:.2f} N/mm² at {ort}"),
                  t(f"- Größte Verschiebung: {s['u_max']:.4f} mm", f"- Largest displacement: {s['u_max']:.4f} mm"),
                  t(f"- Sicherheit S = {S:.2f} ({verdict})", f"- Safety factor S = {S:.2f} ({verdict})")]
        ziel = {"static": t("damit sie stabiler wird (oder Material spart)",
                            "so that it becomes stronger (or saves material)"),
                "modal": t("damit die erste Eigenfrequenz höher liegt", "so that the first natural frequency is higher"),
                "thermal": t("damit das Teil kühler bleibt", "so that the part stays cooler")}[art]
        frage = t(f"Erkläre mir das Ergebnis kurz. Wie kann ich die Konstruktion verbessern, {ziel}, ohne die Funktion zu "
                  "verändern? Gib danach den vollständigen geänderten Code aus.",
                  f"Explain the result to me briefly. How can I improve the design {ziel} without changing what it does? "
                  "Then give me the complete changed code.")
        return "\n".join(z) + "\n\n" + frage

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
