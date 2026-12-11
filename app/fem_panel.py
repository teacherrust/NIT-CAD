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
        return f"{v:.2e}".replace(".", ",")
    return f"{v:.{digits}f}".replace(".", ",")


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

        off = QLabel("<p style='font-size:13px'><b>FEM – Festigkeit berechnen</b></p>"
                     "<p>FEM gibt es in den Reitern <b>FreeCAD</b> und <b>SolidCraft</b>, weil dort echte Flächen "
                     "entstehen (STEP). Gerechnet wird mit FreeCAD (Gmsh und CalculiX).</p>"
                     "<p>OpenSCAD und PythonSCAD liefern nur ein Dreiecksnetz zum Drucken – das reicht für FEM nicht.</p>")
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
        head = QLabel("<b>Festigkeit prüfen (FEM)</b> – wo wird mein Teil am stärksten belastet, hält es? "
                      "<a href='guide:fem'>Anleitung FEM</a>")
        head.setWordWrap(True)
        head.linkActivated.connect(lambda _: self.win.show_guide("fem"))
        g.addWidget(head, r, 0, 1, 4)
        r += 1

        g.addWidget(QLabel("<b>1</b> Flächen:"), r, 0)
        self.b_fix = QPushButton("📌 Einspannung wählen")
        self.b_fix.setToolTip("Im 3D-Bild die Flächen anklicken, an denen das Teil festgehalten wird (blau).")
        self.b_load = QPushButton("➜ Kraftfläche wählen")
        self.b_load.setToolTip("Im 3D-Bild die Flächen anklicken, auf die die Kraft wirkt (rot).")
        for b in (self.b_fix, self.b_load):
            b.setCheckable(True)
        self.b_fix.clicked.connect(lambda on: self._pick("fixed" if on else None))
        self.b_load.clicked.connect(lambda on: self._pick("load" if on else None))
        b_clear = QPushButton("Auswahl löschen")
        b_clear.clicked.connect(self._clear_selection)
        g.addWidget(self.b_fix, r, 1)
        g.addWidget(self.b_load, r, 2)
        g.addWidget(b_clear, r, 3)
        r += 1
        self.sel_label = QLabel()
        theme.style(self.sel_label, "color:$muted")
        g.addWidget(self.sel_label, r, 1, 1, 3)
        r += 1

        g.addWidget(QLabel("<b>2</b> Kraft:"), r, 0)
        self.force = QDoubleSpinBox()
        self.force.setRange(0.01, 1e7)
        self.force.setDecimals(1)
        self.force.setValue(50)
        self.force.setSuffix(" N")
        self.force.setToolTip("1 N ≈ Gewichtskraft von 100 g, 10 N ≈ 1 kg")
        self.dir = QComboBox()
        for text, _ in RICHTUNGEN:
            self.dir.addItem(text)
        self.dir.currentIndexChanged.connect(self._update_arrows)
        g.addWidget(self.force, r, 1)
        g.addWidget(self.dir, r, 2, 1, 2)
        r += 1

        g.addWidget(QLabel("<b>3</b> Werkstoff:"), r, 0)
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

        g.addWidget(QLabel("<b>4</b> Netz:"), r, 0)
        self.mesh = QComboBox()
        for text, _ in NETZE:
            self.mesh.addItem(text)
        self.mesh.setCurrentIndex(1)
        self.b_run = QPushButton("▶ FEM berechnen")
        self.b_run.setStyleSheet("font-weight:600; padding:4px 14px;")
        self.b_run.clicked.connect(self.solve)
        self.b_cancel = QPushButton("Abbrechen")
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
        self.rb_vm = QRadioButton("Spannung")
        self.rb_u = QRadioButton("Verschiebung")
        self.rb_vm.setChecked(True)
        grp = QButtonGroup(self)
        grp.addButton(self.rb_vm)
        grp.addButton(self.rb_u)
        self.rb_vm.toggled.connect(self._display_changed)
        self.cb_limit = QCheckBox("rot = Festigkeit erreicht")
        self.cb_limit.setToolTip("Farbskala endet bei der Festigkeit des Werkstoffs: rote Stellen würden versagen.")
        self.cb_limit.toggled.connect(self._display_changed)
        self.scale = QSlider(Qt.Orientation.Horizontal)
        self.scale.setRange(0, len(UEBERHOEHUNG) - 1)
        self.scale.setToolTip("Verformung überhöht darstellen (die echte Verformung ist meist winzig)")
        self.scale.valueChanged.connect(self._display_changed)
        self.scale_label = QLabel()
        b_model = QPushButton("Modell")
        b_model.setToolTip("Zurück zur normalen Ansicht")
        b_model.clicked.connect(self.show_model)
        sl.addWidget(QLabel("Anzeige:"))
        sl.addWidget(self.rb_vm)
        sl.addWidget(self.rb_u)
        sl.addWidget(self.cb_limit)
        sl.addWidget(QLabel("  Überhöhung:"))
        sl.addWidget(self.scale, 1)
        sl.addWidget(self.scale_label)
        sl.addWidget(b_model)
        self.show_row = show
        g.addWidget(show, r, 0, 1, 4)
        r += 1

        act = QWidget()
        al = QHBoxLayout(act)
        al.setContentsMargins(0, 0, 0, 0)
        self.b_chat = QPushButton("💬 Ergebnis an den Chat")
        self.b_chat.setToolTip("Zusammenfassung in das Chat-Eingabefeld einfügen, z. B. um Verbesserungen zu besprechen")
        self.b_chat.clicked.connect(self.send_to_chat)
        self.b_fc = QPushButton("🧩 FEM in FreeCAD öffnen")
        self.b_fc.setToolTip("Die ganze Analyse (Netz, Randbedingungen, Ergebnis) in FreeCAD ansehen")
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
        txt = f"<span style='color:{theme.c('blue')}'>■</span> Einspannung: {nf} Fläche{'n' if nf != 1 else ''}" \
              f" &nbsp; <span style='color:{theme.c('red2')}'>■</span> Kraft: {nl} Fläche{'n' if nl != 1 else ''}"
        if (nf or nl) and model and not fresh:
            txt += " &nbsp;<i>(Modell geändert – wird beim Rechnen neu zugeordnet)</i>"
        self.sel_label.setText(txt)
        has_res = bool(st.result and model and st.result_step == str(model.step_path))
        self.show_row.setEnabled(has_res)
        self.b_chat.setEnabled(has_res)
        self.b_fc.setEnabled(has_res and bool(st.result.get("fcstd")) and bool(self._freecad() and self._freecad().gui))
        if not has_res:
            if not self._freecad():
                self.result.setText("<b>FreeCAD fehlt.</b> FEM rechnet mit FreeCAD – bitte installieren oder über "
                                    "❓ Hilfe → CAD-Programme als portable Version laden.")
            elif not model:
                self.result.setText("Zuerst ein Modell berechnen (▶ Berechnen). Dann Einspannung und Kraftfläche "
                                    "im 3D-Bild anklicken und „▶ FEM berechnen“.")
            else:
                self.result.setText("Einspannung (blau) und Kraftfläche (rot) im 3D-Bild anklicken, Kraft und "
                                    "Werkstoff einstellen, dann „▶ FEM berechnen“.")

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
        self.mat_label.setText(f"E = {w.E:,.0f} N/mm², {w.R_name} ≈ {w.R:g} N/mm²".replace(",", "."))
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
        self.win._status("Flächen im 3D-Bild anklicken (nochmal klicken = abwählen). Drehen mit gedrückter Maus.", 8000)

    def _ensure_faces(self, then):
        """Flächen des aktuellen Modells laden (einmal je Modell), dann then() aufrufen."""
        st, model, fc = self.st, self._model(), self._freecad()
        if not model:
            self._pick(None, quiet=True)
            QMessageBox.information(self, "FEM", "Zuerst ein Modell berechnen (▶ Berechnen).")
            return
        if not fc:
            self._pick(None, quiet=True)
            QMessageBox.warning(self, "FEM", "FEM rechnet mit FreeCAD. FreeCAD wurde nicht gefunden "
                                "(❓ Hilfe → CAD-Programme).")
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
                QMessageBox.information(self, "FEM", "Bitte zuerst die Einspannung (📌) und die Kraftfläche (➜) "
                                        "im 3D-Bild anklicken.")
            else:
                QMessageBox.information(self, "FEM", "Es fehlt noch " + ("die Einspannung (📌)." if not st.fixed
                                                                         else "die Kraftfläche (➜)."))
            return
        self._ensure_faces(self._solve_now)

    def _solve_now(self):
        st, model, fc = self.st, self._model(), self._freecad()
        if not (st.fixed and st.load):
            QMessageBox.information(self, "FEM", "Die gewählten Flächen gibt es im geänderten Modell nicht mehr. "
                                    "Bitte Einspannung und Kraftfläche neu wählen.")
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
            self.win._status("FEM: Flächen werden vorbereitet …", 0)
        else:
            self.result.setText("⏳ Netz erzeugen und rechnen … (je nach Teil und Netz einige Sekunden bis Minuten)")
            self.win.viewer.set_banner("FEM: vernetzen und rechnen …", "busy")

    def _on_finished(self, mode: str, ok: bool, msg: str, data):
        self.b_run.setEnabled(True)
        self.b_cancel.hide()
        st = self.st
        if mode == "faces":
            self.win._status("", 1)
            if not ok:
                self._after_faces = None
                self._pick(None, quiet=True)
                QMessageBox.warning(self, "FEM", "Die Flächen konnten nicht vorbereitet werden:\n\n" + msg)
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
            self.result.setText(f"<span style='color:{theme.c('red')}'><b>FEM fehlgeschlagen:</b> {msg}</span>")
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
        self.win._status(f"FEM fertig in {data.get('seconds_total', 0):.1f} s", 6000)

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
        self.scale_label.setText("echt" if f == 1 else f"{f:,.0f}-fach".replace(",", "."))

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
        need = 2.0 if "3D-Druck" in w.name or "Holz" in w.name else 1.5
        if S >= need:
            return S, theme.c("green"), f"✔ ausreichend (empfohlen S ≥ {de(need, 1)})"
        if S >= 1:
            return S, theme.c("orange"), f"⚠ knapp – empfohlen S ≥ {de(need, 1)}"
        return S, theme.c("red"), "✖ das Teil versagt (bleibende Verformung oder Bruch)"

    def _summary_html(self, data) -> str:
        s = data["summary"]
        w = WERKSTOFFE[self.mat.currentIndex()]
        S, col, verdict = self.safety(data)
        x, y, z = s["vm_max_at"]
        p99 = s.get("vm_p99", 0)
        peak = ""
        if p99 and s["vm_max"] > 1.6 * p99:
            peak = (f"<br><i>Die Spitze ist viel höher als im Rest des Teils (99 % der Knoten liegen unter "
                    f"{de(p99)} N/mm²) – an scharfen Innenecken und direkt an der Einspannung überschätzt FEM die "
                    f"Spannung (Singularität). Eine Rundung an der Ecke hilft auch dem echten Teil.</i>")
        nodes = f"{s['nodes']:,}".replace(",", ".")
        elems = f"{s['elements']:,}".replace(",", ".")
        return (f"<b>Größte Vergleichsspannung</b> σ<sub>v,max</sub> = <b>{de(s['vm_max'])} N/mm²</b> "
                f"(● im Bild, bei x = {de(x, 1)}, y = {de(y, 1)}, z = {de(z, 1)} mm)<br>"
                f"<b>Größte Verschiebung</b> u<sub>max</sub> = <b>{de(s['u_max'], 3)} mm</b><br>"
                f"<b>Sicherheit</b> S = {w.R_name} / σ<sub>v,max</sub> = {de(w.R, 0)} / {de(s['vm_max'])} = "
                f"<b style='color:{col}'>{de(S, 1) if S < 1000 else '> 1000'}</b> "
                f"<span style='color:{col}'>{verdict}</span><br>"
                f"<span style='color:{theme.c('muted2')}'>Werkstoff {w.name} · Kraft {de(self.force.value(), 1)} N · "
                f"Masse {de(s.get('mass_g', 0), 1)} g · Netz {nodes} Knoten, {elems} Elemente "
                f"(Größe {de(s['element_size'], 1)} mm) · {de(data.get('seconds_total', s['seconds']), 1)} s</span>"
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
        return (f"Ich habe mein Bauteil mit FEM (FreeCAD, CalculiX) berechnet:\n"
                f"- Werkstoff: {w.name} (E = {w.E:g} N/mm², {w.R_name} ≈ {w.R:g} N/mm²)\n"
                f"- Einspannung: {len(st.fixed)} Fläche(n), Kraft {self.force.value():g} N auf {len(st.load)} "
                f"Fläche(n), Richtung: {richt}\n"
                f"- Größte Vergleichsspannung (von Mises): {s['vm_max']:.2f} N/mm² bei "
                f"x = {s['vm_max_at'][0]:.1f}, y = {s['vm_max_at'][1]:.1f}, z = {s['vm_max_at'][2]:.1f} mm\n"
                f"- Größte Verschiebung: {s['u_max']:.4f} mm\n"
                f"- Sicherheit S = {S:.2f} ({verdict})\n\n"
                f"Erkläre mir das Ergebnis kurz. Wie kann ich die Konstruktion verbessern, damit sie stabiler wird "
                f"(oder Material spart), ohne die Funktion zu verändern? Gib danach den vollständigen geänderten "
                f"Code aus.")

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
        self.win._status(f"FreeCAD wird geöffnet: {target}", 6000)
