"""Fenster „Für den Lasercutter“: Schnittstelle wählen, Umriss ansehen, als SVG oder DXF speichern."""
from __future__ import annotations

import html
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, QSettings, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFileDialog, QFormLayout,
                               QHBoxLayout, QLabel, QMessageBox, QSlider, QVBoxLayout, QWidget)

import laser
import theme

FORMATE = (("svg", "SVG – für die meisten Laserprogramme (LightBurn, Inkscape, xTool, Trotec Ruby)"),
           ("dxf", "DXF – für CAD- und ältere Laserprogramme (RDWorks, LaserCAD)"),
           ("beide", "SVG und DXF"))
DICK_MM = 12.0          # dicker kann kaum ein Schullaser schneiden


def _mm(v: float, stellen: int = 1) -> str:
    return f"{v:.{stellen}f}".replace(".", ",")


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
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Hier schneidet die Ebene das Modell nicht.")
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
        p.setPen(theme.qc("muted"))
        p.drawText(QRectF(0, self.height() - 20, self.width(), 18), Qt.AlignmentFlag.AlignCenter,
                   f"{_mm(b)} × {_mm(h)} mm")


class LaserDialog(QDialog):
    def __init__(self, parent, stl: Path, titel: str, ordner: Path):
        super().__init__(parent)
        self.setWindowTitle("Für den Lasercutter (SVG, DXF)")
        self.titel = titel
        self.ordner = ordner
        self.dreiecke = laser.lade_stl(stl)            # LaserFehler → der Aufrufer meldet es
        self.lo, self.hi = laser.grenzen(self.dreiecke)
        self.umriss: laser.Umriss | None = None
        self.gespeichert: list[Path] = []
        s = QSettings()

        lay = QVBoxLayout(self)
        intro = QLabel("Das Modell wird an einer Stelle durchgeschnitten – wie mit einem Messer. Der Umriss wird als "
                       "Zeichnung für den Lasercutter gespeichert: <b>rote Linien = schneiden</b>, Maße in mm. "
                       "Für flache Teile aus Sperrholz, Pappe oder Acryl die Mitte der Platte nehmen.")
        intro.setWordWrap(True)
        lay.addWidget(intro)

        form = QFormLayout()
        self.achse = QComboBox()
        for key, text in laser.ACHSEN_TEXT.items():
            self.achse.addItem(text, key)
        form.addRow("Blickrichtung:", self.achse)
        zeile = QHBoxLayout()
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 1000)
        self.hoehe = QDoubleSpinBox()
        self.hoehe.setDecimals(2)
        self.hoehe.setSingleStep(0.1)
        self.hoehe.setSuffix(" mm")
        self.hoehe.setToolTip("Abstand der Schnittebene von der Unterseite des Modells (in Blickrichtung)")
        zeile.addWidget(self.slider, 1)
        zeile.addWidget(self.hoehe)
        form.addRow("Schnitt bei:", zeile)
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
        form2.addRow("Format:", self.format)
        lay.addLayout(form2)

        bb = QDialogButtonBox()
        self.b_save = bb.addButton("Speichern …", QDialogButtonBox.ButtonRole.AcceptRole)
        bb.addButton("Schließen", QDialogButtonBox.ButtonRole.RejectRole)
        bb.accepted.connect(self.speichern_dialog)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

        self._timer = QTimer(self, singleShot=True, interval=60)
        self._timer.timeout.connect(self.rechnen)
        self._sync = False
        self.achse.currentIndexChanged.connect(self._neue_achse)
        self.slider.valueChanged.connect(self._von_slider)
        self.hoehe.valueChanged.connect(self._von_spinbox)
        theme.T.changed.connect(self.vorschau.neu_zeichnen)
        self.resize(640, 640)
        self._neue_achse()

    # ------------------------------------------------------------------ Schnitthöhe
    @property
    def key(self) -> str:
        return self.achse.currentData()

    def _bereich(self) -> tuple[float, float]:
        """(Unterseite, Dicke) in Blickrichtung."""
        i = laser.ACHSEN[self.key][2]
        return self.lo[i], self.hi[i] - self.lo[i]

    def _neue_achse(self):
        _unten, dicke = self._bereich()
        self._sync = True
        self.hoehe.setRange(0.0, round(dicke, 2))
        self.hoehe.setValue(round(dicke / 2, 2))
        self.slider.setValue(500)
        self._sync = False
        self.rechnen()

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

    def schnitthoehe(self) -> float:
        """Absolute Höhe der Schnittebene; ganz oben und ganz unten etwas nach innen (sonst nur eine Fläche)."""
        unten, dicke = self._bereich()
        rel = min(max(self.hoehe.value(), 0.0), dicke)
        eps = min(0.01, dicke / 100)
        return unten + min(max(rel, eps), dicke - eps)

    # ------------------------------------------------------------------ Rechnen und Anzeigen
    def rechnen(self):
        u = laser.schnitt(self.dreiecke, self.schnitthoehe(), self.key)
        self.umriss = u
        self.vorschau.zeige(u)
        _unten, dicke = self._bereich()
        self.b_save.setEnabled(not u.leer)
        if u.leer:
            self.info.setText("")
        else:
            b, h = u.groesse
            loecher = (f", davon {u.loecher} " + ("Loch" if u.loecher == 1 else "Löcher")) if u.loecher else ""
            self.info.setText(f"Teil: <b>{_mm(b)} × {_mm(h)} mm</b> · Plattendicke {_mm(dicke)} mm · "
                              f"{len(u.konturen)} Linienzug" + ("" if len(u.konturen) == 1 else "e") +
                              f"{loecher} · Schnittlänge {_mm(u.laenge(), 0)} mm")
        hinweise = []
        if u.offen:
            hinweise.append(f"{u.offen} Linienzug{'' if u.offen == 1 else 'e'} ist nicht geschlossen (orange). "
                            "Das Modell hat dort eine Lücke – der Laser schneidet das Teil dann nicht ganz heraus.")
        if dicke > DICK_MM:
            hinweise.append(f"Das Modell ist in dieser Blickrichtung {_mm(dicke)} mm dick. Ein Lasercutter schneidet "
                            "nur flache Platten – gespeichert wird nur der Umriss an der gewählten Stelle.")
        self.warnung.setText("⚠ " + "<br>⚠ ".join(html.escape(h) for h in hinweise))
        self.warnung.setVisible(bool(hinweise))

    # ------------------------------------------------------------------ Speichern
    def speichern(self, pfad: Path, fmt: str | None = None) -> list[Path]:
        """Ohne Rückfragen speichern (auch für den Selbsttest). fmt: svg, dxf oder beide."""
        fmt = fmt or self.format.currentData()
        if self.umriss is None or self.umriss.leer:
            raise laser.LaserFehler("An dieser Stelle schneidet die Ebene das Modell nicht.")
        endungen = {"svg": [".svg"], "dxf": [".dxf"], "beide": [".svg", ".dxf"]}[fmt]
        pfad = Path(pfad)
        return [laser.speichere(pfad.with_suffix(e), self.umriss, self.titel) for e in endungen]

    def speichern_dialog(self):
        fmt = self.format.currentData()
        QSettings().setValue("laser/format", fmt)
        self.ordner.mkdir(parents=True, exist_ok=True)
        endung = "dxf" if fmt == "dxf" else "svg"
        filter_ = "DXF-Zeichnung (*.dxf)" if fmt == "dxf" else "SVG-Zeichnung (*.svg)"
        pfad, _ = QFileDialog.getSaveFileName(self, "Zeichnung für den Lasercutter speichern",
                                              str(self.ordner / f"{self.titel}.{endung}"), filter_)
        if not pfad:
            return
        try:
            self.gespeichert = self.speichern(Path(pfad), fmt)
        except (OSError, laser.LaserFehler) as exc:
            QMessageBox.warning(self, "Lasercutter", f"Die Zeichnung konnte nicht gespeichert werden:\n\n{exc}")
            return
        box = QMessageBox(self)
        box.setWindowTitle("Lasercutter")
        box.setIcon(QMessageBox.Icon.Information)
        namen = "<br>".join(html.escape(str(p)) for p in self.gespeichert)
        box.setText(f"<b>Gespeichert.</b><br><br>{namen}<br><br>Die Datei im Programm des Lasercutters öffnen und "
                    "dort Material, Leistung und Geschwindigkeit einstellen. Die Größe in mm bleibt erhalten.")
        b_folder = box.addButton("Ordner öffnen", QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Ok)
        box.exec()
        if box.clickedButton() is b_folder:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.gespeichert[0].parent)))
        self.accept()
