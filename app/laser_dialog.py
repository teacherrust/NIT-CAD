"""Fenster „Für den Lasercutter“: Schnitt oder Schatten, auf Wunsch Gravur, Vorschau, als SVG oder DXF speichern."""
from __future__ import annotations

import html
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, QSettings, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFileDialog,
                               QFormLayout, QHBoxLayout, QLabel, QMessageBox, QSlider, QVBoxLayout, QWidget)

import laser
import theme
from sprache import dezimal, t

FORMATE = (("svg", t("SVG – für die meisten Laserprogramme (LightBurn, Inkscape, xTool, Trotec Ruby)",
                     "SVG – for most laser programs (LightBurn, Inkscape, xTool, Trotec Ruby)")),
           ("dxf", t("DXF – für CAD- und ältere Laserprogramme (RDWorks, LaserCAD)",
                     "DXF – for CAD and older laser programs (RDWorks, LaserCAD)")),
           ("beide", t("SVG und DXF", "SVG and DXF")))
DICK_MM = 12.0          # dicker kann kaum ein Schullaser schneiden
GRAVUR_UNTER_MM = 0.1   # Gravur: so weit unter der Oberseite schneiden (Vorgabe)


def _mm(v: float, stellen: int = 1) -> str:
    return dezimal(f"{v:.{stellen}f}")


class Vorschau(QWidget):
    """Zeichnet den Umriss: Material hellrot, Schnittlinien rot, offene Linien orange gestrichelt."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.umriss: laser.Umriss | None = None
        self.setMinimumSize(420, 280)

    def zeige(self, u: laser.Umriss | None):
        self.umriss = u
        self.update()

    def neu_zeichnen(self, _dunkel: bool = False):
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), theme.qc("viewer_bg"))
        u = self.umriss
        if u is None or u.leer:
            p.setPen(theme.qc("muted2"))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                       t("Hier schneidet die Ebene das Modell nicht.", "The plane does not cut the model here."))
            return
        x0, y0, x1, y1 = u.grenzen
        rand = 18
        b, h = max(x1 - x0, 1e-6), max(y1 - y0, 1e-6)
        s = min((self.width() - 2 * rand) / b, (self.height() - 2 * rand - 16) / h)
        ox = (self.width() - b * s) / 2
        oy = (self.height() - 16 - h * s) / 2

        def pt(q) -> QPointF:
            return QPointF(ox + (q[0] - x0) * s, oy + (y1 - q[1]) * s)

        flaeche = QPainterPath()
        flaeche.setFillRule(Qt.FillRule.OddEvenFill)
        offen = QPainterPath()
        for k in u.konturen:
            weg = flaeche if k.geschlossen else offen
            weg.moveTo(pt(k.punkte[0]))
            for q in k.punkte[1:]:
                weg.lineTo(pt(q))
            if k.geschlossen:
                weg.closeSubpath()
        rot = QColor(laser.FARBE)
        fuell = QColor(rot)
        fuell.setAlpha(45)
        p.fillPath(flaeche, fuell)
        p.setPen(QPen(rot, 1.6))
        p.drawPath(flaeche)
        p.setPen(QPen(QColor("#f59e0b"), 2.0, Qt.PenStyle.DashLine))
        p.drawPath(offen)
        if u.gravur:
            gravur = QPainterPath()
            for k in u.gravur:
                gravur.moveTo(pt(k.punkte[0]))
                for q in k.punkte[1:]:
                    gravur.lineTo(pt(q))
                gravur.closeSubpath()
            blau = QColor(laser.FARBE_GRAVUR)
            p.setPen(QPen(blau, 1.4))
            p.drawPath(gravur)
        p.setPen(theme.qc("muted"))
        p.drawText(QRectF(0, self.height() - 20, self.width(), 18), Qt.AlignmentFlag.AlignCenter,
                   f"{_mm(b)} × {_mm(h)} mm")


class LaserDialog(QDialog):
    def __init__(self, parent, stl: Path, titel: str, ordner: Path):
        super().__init__(parent)
        self.setWindowTitle(t("Für den Lasercutter (SVG, DXF)", "For the laser cutter (SVG, DXF)"))
        self.titel = titel
        self.ordner = ordner
        self.dreiecke = laser.lade_stl(stl)            # LaserFehler → der Aufrufer meldet es
        self.lo, self.hi = laser.grenzen(self.dreiecke)
        self.umriss: laser.Umriss | None = None
        self.gespeichert: list[Path] = []
        s = QSettings()

        lay = QVBoxLayout(self)
        intro = QLabel(t("Der Umriss des Modells wird als Zeichnung für den Lasercutter gespeichert: <b>rote Linien = "
                         "schneiden</b>, <b style='color:#2563eb'>blaue = gravieren</b>, Maße in mm. <b>Schnitt</b>: wie "
                         "mit einem Messer an einer Stelle durchgeschnitten – für flache Teile die Mitte der Platte "
                         "nehmen. <b>Schatten</b>: der ganze Umriss, auch bei Schrägen und Fasen.",
                         "The outline of the model is saved as a drawing for the laser cutter: <b>red lines = "
                         "cut</b>, <b style='color:#2563eb'>blue = engrave</b>, dimensions in mm. <b>Cut</b>: as "
                         "if sliced with a knife at one height – for flat parts, take the middle of the plate. "
                         "<b>Shadow</b>: the full outline, even with slopes and chamfers."))
        intro.setWordWrap(True)
        lay.addWidget(intro)

        form = QFormLayout()
        self.art = QComboBox()
        for key, text in laser.ARTEN.items():
            self.art.addItem(text, key)
        self.art.setCurrentIndex(max(self.art.findData(s.value("laser/art", "schnitt", type=str)), 0))
        form.addRow(t("Umriss:", "Outline:"), self.art)
        self.achse = QComboBox()
        for key, text in laser.ACHSEN_TEXT.items():
            self.achse.addItem(text, key)
        form.addRow(t("Blickrichtung:", "Direction of view:"), self.achse)
        zeile = QHBoxLayout()
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 1000)
        self.hoehe = QDoubleSpinBox()
        self.hoehe.setDecimals(2)
        self.hoehe.setSingleStep(0.1)
        self.hoehe.setSuffix(" mm")
        self.hoehe.setToolTip(t("Abstand der Schnittebene von der Unterseite des Modells (in Blickrichtung)",
                                "Distance of the cutting plane from the bottom of the model (in the direction of "
                                "view)"))
        zeile.addWidget(self.slider, 1)
        zeile.addWidget(self.hoehe)
        self.l_hoehe = QLabel(t("Schnitt bei:", "Cut at:"))
        form.addRow(self.l_hoehe, zeile)
        gz = QHBoxLayout()
        self.cb_gravur = QCheckBox(t("zweiter Schnitt bei", "second cut at"))
        self.cb_gravur.setChecked(s.value("laser/gravur", False, type=bool))
        self.cb_gravur.setToolTip(t("Linien eines zweiten Schnitts, die nicht zum Umriss gehören, werden blau: "
                                    "Schrift, Mulden und Vertiefungen. Für Schrift in einer Mulde die Höhe knapp unter "
                                    "den Boden der Mulde stellen.",
                                    "Lines of a second cut that are not part of the outline become blue: "
                                    "lettering, hollows and recesses. For lettering in a hollow, set the height "
                                    "just below the bottom of the hollow."))
        self.g_slider = QSlider(Qt.Orientation.Horizontal)
        self.g_slider.setRange(0, 1000)
        self.g_hoehe = QDoubleSpinBox()
        self.g_hoehe.setDecimals(2)
        self.g_hoehe.setSingleStep(0.1)
        self.g_hoehe.setSuffix(" mm")
        self.g_hoehe.setToolTip(t("Abstand des zweiten Schnitts von der Unterseite (Vorgabe: knapp unter der Oberseite)",
                                  "Distance of the second cut from the bottom (default: just below the top)"))
        gz.addWidget(self.cb_gravur)
        gz.addWidget(self.g_slider, 1)
        gz.addWidget(self.g_hoehe)
        form.addRow(t("Gravur (blau):", "Engraving (blue):"), gz)
        lay.addLayout(form)

        self.vorschau = Vorschau()
        lay.addWidget(self.vorschau, 1)
        self.info = QLabel()
        self.info.setWordWrap(True)
        lay.addWidget(self.info)
        self.warnung = QLabel()
        self.warnung.setWordWrap(True)
        theme.style(self.warnung, "color:$warn_text; background:$warn_bg; border:1px solid $warn_line;"
                                  " border-radius:4px; padding:4px 6px;")
        lay.addWidget(self.warnung)

        form2 = QFormLayout()
        self.format = QComboBox()
        for key, text in FORMATE:
            self.format.addItem(text, key)
        i = self.format.findData(s.value("laser/format", "svg", type=str))
        self.format.setCurrentIndex(max(i, 0))
        form2.addRow(t("Format:", "Format:"), self.format)
        lay.addLayout(form2)

        bb = QDialogButtonBox()
        self.b_save = bb.addButton(t("Speichern …", "Save …"), QDialogButtonBox.ButtonRole.AcceptRole)
        bb.addButton(t("Schließen", "Close"), QDialogButtonBox.ButtonRole.RejectRole)
        bb.accepted.connect(self.speichern_dialog)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

        self._timer = QTimer(self, singleShot=True, interval=60)
        self._timer.timeout.connect(self.rechnen)
        self._sync = False
        self._schatten: dict[str, laser.Umriss] = {}      # je Blickrichtung nur einmal rechnen
        self._vorschlag_da = False                       # Gravurhöhe schon vorgeschlagen?
        self.art.currentIndexChanged.connect(self._neue_art)
        self.achse.currentIndexChanged.connect(self._neue_achse)
        self.slider.valueChanged.connect(self._von_slider)
        self.hoehe.valueChanged.connect(self._von_spinbox)
        self.g_slider.valueChanged.connect(self._von_g_slider)
        self.g_hoehe.valueChanged.connect(self._von_g_spinbox)
        self.cb_gravur.toggled.connect(self._gravur_an)
        theme.T.changed.connect(self.vorschau.neu_zeichnen)
        self.resize(660, 700)
        self._neue_art()

    # ------------------------------------------------------------------ Schnitthöhe
    @property
    def key(self) -> str:
        return self.achse.currentData()

    def _bereich(self) -> tuple[float, float]:
        """(Unterseite, Dicke) in Blickrichtung."""
        i = laser.ACHSEN[self.key][2]
        return self.lo[i], self.hi[i] - self.lo[i]

    def _neue_art(self):
        schatten = self.art.currentData() == "schatten"
        for w in (self.l_hoehe, self.slider, self.hoehe):
            w.setEnabled(not schatten)
        self._neue_achse()

    def _gravur_an(self, an: bool):
        self.g_slider.setEnabled(an)
        self.g_hoehe.setEnabled(an)
        if an and not self._vorschlag_da:
            self._gravur_vorschlagen()
        self.rechnen()

    def _gravur_vorschlagen(self):
        """Höhe der Gravur vorschlagen: knapp unter der Stufe mit den meisten Gravurlinien (laser.gravur_vorschlag)."""
        self._vorschlag_da = True
        unten, dicke = self._bereich()
        if self.art.currentData() == "schatten":
            haupt, ab = self._schatten_umriss(), unten
        else:
            haupt, ab = laser.schnitt(self.dreiecke, self.schnitthoehe(), self.key), self.schnitthoehe()
        if haupt.leer:
            return
        h = laser.gravur_vorschlag(self.dreiecke, haupt, ab)
        if h is None:
            return
        self._sync = True
        self.g_hoehe.setValue(round(h - unten, 2))
        self.g_slider.setValue(round(1000 * (h - unten) / dicke) if dicke > 0 else 0)
        self._sync = False

    def _schatten_umriss(self) -> laser.Umriss:
        if self.key not in self._schatten:
            self._schatten[self.key] = laser.schatten(self.dreiecke, self.key)
        return self._schatten[self.key]

    def _neue_achse(self):
        _unten, dicke = self._bereich()
        self._sync = True
        self.hoehe.setRange(0.0, round(dicke, 2))
        self.hoehe.setValue(round(dicke / 2, 2))
        self.slider.setValue(500)
        self.g_hoehe.setRange(0.0, round(dicke, 2))
        g = max(dicke - min(GRAVUR_UNTER_MM, dicke / 20), 0.0)
        self.g_hoehe.setValue(round(g, 2))
        self.g_slider.setValue(round(1000 * g / dicke) if dicke > 0 else 0)
        self._sync = False
        self._vorschlag_da = False
        self._gravur_an(self.cb_gravur.isChecked())

    def _von_slider(self, v: int):
        if self._sync:
            return
        self._sync = True
        self.hoehe.setValue(self._bereich()[1] * v / 1000)
        self._sync = False
        self._timer.start()

    def _von_spinbox(self, v: float):
        if self._sync:
            return
        dicke = self._bereich()[1]
        self._sync = True
        self.slider.setValue(round(1000 * v / dicke) if dicke > 0 else 0)
        self._sync = False
        self._timer.start()

    def _von_g_slider(self, v: int):
        if self._sync:
            return
        self._sync = True
        self.g_hoehe.setValue(self._bereich()[1] * v / 1000)
        self._sync = False
        self._timer.start()

    def _von_g_spinbox(self, v: float):
        if self._sync:
            return
        dicke = self._bereich()[1]
        self._sync = True
        self.g_slider.setValue(round(1000 * v / dicke) if dicke > 0 else 0)
        self._sync = False
        self._timer.start()

    def _absolut(self, rel: float) -> float:
        """Höhe über der Unterseite → absolute Höhe; ganz oben und ganz unten etwas nach innen (sonst nur eine
        Fläche)."""
        unten, dicke = self._bereich()
        rel = min(max(rel, 0.0), dicke)
        eps = min(0.01, dicke / 100)
        return unten + min(max(rel, eps), dicke - eps)

    def schnitthoehe(self) -> float:
        """Absolute Höhe der Schnittebene."""
        return self._absolut(self.hoehe.value())

    # ------------------------------------------------------------------ Rechnen und Anzeigen
    def rechnen(self):
        if self.art.currentData() == "schatten":
            u = laser.Umriss(self._schatten_umriss().konturen, 0.0, self.key, "schatten")
        else:
            u = laser.schnitt(self.dreiecke, self.schnitthoehe(), self.key)
        if self.cb_gravur.isChecked() and not u.leer:
            u.gravur_hoehe = self._absolut(self.g_hoehe.value())
            u.gravur = laser.gravur(self.dreiecke, u.gravur_hoehe, u)
        self.umriss = u
        self.vorschau.zeige(u)
        _unten, dicke = self._bereich()
        self.b_save.setEnabled(not u.leer)
        if u.leer:
            self.info.setText("")
        else:
            b, h = u.groesse
            loecher = (t(f", davon {u.loecher} ",
                         f", including {u.loecher} ") + (t("Loch", "hole") if u.loecher == 1 else t("Löcher",
                                                                                  "holes"))) if u.loecher else ""
            self.info.setText(t(f"Teil: <b>{_mm(b)} × {_mm(h)} mm</b> · Plattendicke {_mm(dicke)} mm · ",
                                f"Part: <b>{_mm(b)} × {_mm(h)} mm</b> · plate thickness {_mm(dicke)} mm · ") +
                              (t("1 Linienzug",
                                 "1 path") if len(u.konturen) == 1 else t(f"{len(u.konturen)} Linienzüge",
                                                                            f"{len(u.konturen)} paths")) +
                              t(f"{loecher} · Schnittlänge {_mm(u.laenge(), 0)} mm",
                                f"{loecher} · cutting length {_mm(u.laenge(), 0)} mm") +
                              (t(f"<br><span style='color:#2563eb'>Gravur: "
                                 f"{'1 Linienzug' if len(u.gravur) == 1 else f'{len(u.gravur)} Linienzüge'} · "
                                 f"{_mm(u.gravur_laenge(), 0)} mm</span>",
                                 "<br><span style='color:#2563eb'>Engraving: "
                                 f"{'1 path' if len(u.gravur) == 1 else f'{len(u.gravur)} paths'} · "
                                 f"{_mm(u.gravur_laenge(), 0)} mm</span>")
                               if u.gravur else ""))
        hinweise = []
        if u.gravur:
            hinweise.append(t("Blau = gravieren: Im Laserprogramm die blaue Ebene auf Gravieren stellen (Füllen oder "
                              "Linie, wenig Leistung) – sonst schneidet der Laser dort durch.",
                              "Blue = engrave: in the laser program, set the blue layer to engraving (fill or "
                              "line, low power) – otherwise the laser cuts right through there."))
        elif self.cb_gravur.isChecked() and not u.leer:
            hinweise.append(t("Bei dieser Höhe gibt es nichts zu gravieren. Für Schrift oder eine Mulde die Höhe knapp "
                              "unter deren Oberkante stellen.",
                              "There is nothing to engrave at this height. For lettering or a hollow, set the "
                              "height just below its top edge."))
        if u.offen:
            hinweise.append(t(f"{u.offen} Linienzug{'' if u.offen == 1 else 'e'} ist nicht geschlossen (orange). "
                              "Das Modell hat dort eine Lücke – der Laser schneidet das Teil dann nicht ganz heraus.",
                              f"{u.offen} path{' is' if u.offen == 1 else 's are'} not closed (orange). The model "
                              "has a gap there – the laser will not cut the part out completely."))
        if dicke > DICK_MM and u.art == "schnitt":
            hinweise.append(t(f"Das Modell ist in dieser Blickrichtung {_mm(dicke)} mm dick. Ein Lasercutter schneidet "
                              "nur flache Platten – gespeichert wird nur der Umriss an der gewählten Stelle.",
                              f"Seen from this direction, the model is {_mm(dicke)} mm thick. A laser cutter only "
                              "cuts flat plates – only the outline at the chosen height will be saved."))
        self.warnung.setText("⚠ " + "<br>⚠ ".join(html.escape(h) for h in hinweise))
        self.warnung.setVisible(bool(hinweise))

    # ------------------------------------------------------------------ Speichern
    def speichern(self, pfad: Path, fmt: str | None = None) -> list[Path]:
        """Ohne Rückfragen speichern (auch für den Selbsttest). fmt: svg, dxf oder beide."""
        fmt = fmt or self.format.currentData()
        if self.umriss is None or self.umriss.leer:
            raise laser.LaserFehler(t("An dieser Stelle schneidet die Ebene das Modell nicht.",
                                      "The plane does not cut the model here."))
        endungen = {"svg": [".svg"], "dxf": [".dxf"], "beide": [".svg", ".dxf"]}[fmt]
        pfad = Path(pfad)
        return [laser.speichere(pfad.with_suffix(e), self.umriss, self.titel) for e in endungen]

    def speichern_dialog(self):
        fmt = self.format.currentData()
        s = QSettings()
        s.setValue("laser/format", fmt)
        s.setValue("laser/art", self.art.currentData())
        s.setValue("laser/gravur", self.cb_gravur.isChecked())
        self.ordner.mkdir(parents=True, exist_ok=True)
        endung = "dxf" if fmt == "dxf" else "svg"
        filter_ = t("DXF-Zeichnung (*.dxf)",
                    "DXF drawing (*.dxf)") if fmt == "dxf" else t("SVG-Zeichnung (*.svg)", "SVG drawing (*.svg)")
        pfad, _ = QFileDialog.getSaveFileName(self, t("Zeichnung für den Lasercutter speichern",
                                                      "Save drawing for the laser cutter"),
                                              str(self.ordner / f"{self.titel}.{endung}"), filter_)
        if not pfad:
            return
        try:
            self.gespeichert = self.speichern(Path(pfad), fmt)
        except (OSError, laser.LaserFehler) as exc:
            QMessageBox.warning(self, t("Lasercutter",
                                        "Laser cutter"), t(f"Die Zeichnung konnte nicht gespeichert werden:\n\n{exc}",
                                                       f"The drawing could not be saved:\n\n{exc}"))
            return
        box = QMessageBox(self)
        box.setWindowTitle(t("Lasercutter", "Laser cutter"))
        box.setIcon(QMessageBox.Icon.Information)
        namen = "<br>".join(html.escape(str(p)) for p in self.gespeichert)
        box.setText(t(f"<b>Gespeichert.</b><br><br>{namen}<br><br>Die Datei im Programm des Lasercutters öffnen und "
                      "dort Material, Leistung und Geschwindigkeit einstellen. Die Größe in mm bleibt erhalten.",
                      f"<b>Saved.</b><br><br>{namen}<br><br>Open the file in the laser cutter’s program and set "
                      "material, power and speed there. The size in mm is kept."))
        b_folder = box.addButton(t("Ordner öffnen", "Open folder"), QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Ok)
        box.exec()
        if box.clickedButton() is b_folder:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.gespeichert[0].parent)))
        self.accept()
