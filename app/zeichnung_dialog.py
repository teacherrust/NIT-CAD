"""Fenster „Technische Zeichnung“: drei Ansichten mit Maßen, auf Wunsch eine als Schnitt, Schriftfeld ausfüllen, als
PDF speichern."""
from __future__ import annotations

import html
import threading
from pathlib import Path

from PySide6.QtCore import QRectF, QSettings, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QPainter
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFileDialog, QFormLayout,
                               QHBoxLayout, QLabel, QLineEdit, QMessageBox, QVBoxLayout, QWidget)

import laser
import theme
import zeichnung
import zeichnung_schnitt
from sprache import t


class Blattvorschau(QWidget):
    """Das Blatt so groß wie möglich, als Vektorgrafik (bleibt bei jeder Größe scharf)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.z: zeichnung.Zeichnung | None = None
        self.blatt: zeichnung.Blatt | None = None
        self.setMinimumSize(560, 400)

    def zeige(self, z: zeichnung.Zeichnung, blatt: zeichnung.Blatt):
        self.z, self.blatt = z, blatt
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.fillRect(self.rect(), theme.qc("panel_bg"))
        if self.z is None or self.blatt is None:
            return
        w, h = zeichnung.A4
        k = min((self.width() - 16) / w, (self.height() - 16) / h)
        x0, y0 = (self.width() - w * k) / 2, (self.height() - h * k) / 2
        p.fillRect(QRectF(x0, y0, w * k, h * k), QColor("#ffffff"))      # Papier bleibt weiß
        p.setPen(theme.qc("line"))
        p.drawRect(QRectF(x0, y0, w * k, h * k))
        p.translate(x0, y0)
        p.scale(k, k)
        zeichnung.zeichne(p, self.z, self.blatt)
        p.end()


class ZeichnungDialog(QDialog):
    _freecad_fertig = Signal(object)          # dict mit Kanten oder ZeichnungFehler (aus dem Hintergrund)

    def __init__(self, parent, stl: Path, titel: str, ordner: Path, step: Path | None = None,
                 freecad: list[str] | None = None, arbeit: Path | None = None, warten: bool = False):
        """step + freecad (Befehl für freecadcmd): genaue Kanten aus FreeCAD rechnen – im Hintergrund, mit
        warten=True sofort (Selbsttest). Bis dahin und wenn es nicht klappt: Kanten aus dem Dreiecksnetz."""
        super().__init__(parent)
        self.setWindowTitle(t("Technische Zeichnung (PDF)", "Technical drawing (PDF)"))
        self.ordner = ordner
        self.dateiname = titel
        self.gespeichert: Path | None = None
        s = QSettings()
        self.z = zeichnung.aus_netz(laser.lade_stl(stl), titel)     # Fehler meldet der Aufrufer
        self.z.name = s.value("abgabe/name", "", type=str)
        self.z.klasse = s.value("abgabe/klasse", "", type=str)

        lay = QVBoxLayout(self)
        intro = QLabel(t("Drei Ansichten nach DIN, wie im Technikunterricht: <b>Vorderansicht</b>, darunter die "
                         "<b>Draufsicht</b>, rechts daneben die <b>Seitenansicht von links</b> (Projektionsmethode 1). "
                         "Mit Gesamtmaßen, Durchmessern und Lage der Bohrungen, Radien, Fasen und Winkeln. "
                         "Verdeckte Kanten sind gestrichelt, Mittellinien strichpunktiert. Ein <b>Schnitt</b> zeigt "
                         "das Innere: Geschnittenes Material ist schraffiert.",
                         "Three views as in a technology lesson (German/European standard): <b>front view</b>, "
                         "below it the <b>top view</b>, to the right the <b>view from the left</b> (first-angle "
                         "projection). With overall dimensions, diameters and positions of the holes, radii, "
                         "chamfers and angles. Hidden edges are dashed, centre lines are dash-dotted. A <b>section</b> "
                         "shows the inside: cut material is hatched."))
        intro.setWordWrap(True)
        lay.addWidget(intro)

        form = QFormLayout()
        self.titel = QLineEdit(titel)
        self.name = QLineEdit(self.z.name)
        self.name.setPlaceholderText(t("Vor- und Nachname", "First name and surname"))
        self.klasse = QLineEdit(self.z.klasse)
        self.klasse.setPlaceholderText(t("z. B. 9b", "e.g. 9b"))
        self.klasse.setMaximumWidth(120)
        zeile = QHBoxLayout()
        zeile.addWidget(self.name, 1)
        zeile.addWidget(QLabel(t("Klasse:", "Class:")))
        zeile.addWidget(self.klasse)
        form.addRow(t("Benennung:", "Title:"), self.titel)
        form.addRow(t("Gezeichnet:", "Drawn by:"), zeile)
        zeile2 = QHBoxLayout()
        self.massstab = QComboBox()
        self.massstab.addItem(t("Automatisch", "Automatic"), 0.0)
        for m in zeichnung.MASSSTAEBE:
            self.massstab.addItem(zeichnung.massstab_text(m), m)
        self.massstab.setToolTip(t("Automatisch: der größte genormte Maßstab, bei dem alles aufs Blatt passt",
                                   "Automatic: the largest standard scale at which everything fits on the sheet"))
        self.cb_verdeckt = QCheckBox(t("verdeckte Kanten (gestrichelt)", "hidden edges (dashed)"))
        self.cb_verdeckt.setChecked(s.value("zeichnung/verdeckte", True, type=bool))
        zeile2.addWidget(self.massstab)
        zeile2.addSpacing(16)
        zeile2.addWidget(self.cb_verdeckt)
        zeile2.addStretch(1)
        form.addRow(t("Maßstab:", "Scale:"), zeile2)
        zeile3 = QHBoxLayout()
        self.schnitt = QComboBox()
        self.schnitt.addItem(t("ohne Schnitt", "no section"), "")
        self.schnitt.addItem(t("Vorderansicht als Schnitt A–A", "Front view as section A–A"), "vorn")
        self.schnitt.addItem(t("Seitenansicht als Schnitt A–A", "Side view as section A–A"), "links")
        self.schnitt.setToolTip(t("Das Teil wird in Gedanken durchgeschnitten und die vordere Hälfte weggenommen – so sieht "
                                  "man, wie tief Bohrungen sind und wie dick Wände.",
                                  "The part is cut in your mind and the front half is taken away – this shows how deep "
                                  "holes are and how thick walls are."))
        self.schnitt_name = QLabel()
        self.schnitt_lage = QDoubleSpinBox()
        self.schnitt_lage.setDecimals(1)
        self.schnitt_lage.setSuffix(" mm")
        self.schnitt_lage.setKeyboardTracking(False)
        self.schnitt_lage.setToolTip(t("Lage der Schnittebene. Der Vorschlag geht durch die Bohrungen, sonst durch die "
                                       "Mitte.",
                                       "Position of the cutting plane. The suggestion goes through the holes, otherwise "
                                       "through the middle."))
        zeile3.addWidget(self.schnitt)
        zeile3.addSpacing(16)
        zeile3.addWidget(self.schnitt_name)
        zeile3.addWidget(self.schnitt_lage)
        zeile3.addStretch(1)
        form.addRow(t("Schnitt:", "Section:"), zeile3)
        lay.addLayout(form)

        self.vorschau = Blattvorschau()
        lay.addWidget(self.vorschau, 1)
        self.info = QLabel()
        self.info.setWordWrap(True)
        theme.style(self.info, "color:$muted;")
        lay.addWidget(self.info)
        self.warnung = QLabel()
        self.warnung.setWordWrap(True)
        theme.style(self.warnung, "color:$warn_text; background:$warn_bg; border:1px solid $warn_line;"
                                  " border-radius:4px; padding:4px 6px;")
        self.warnung.hide()
        lay.addWidget(self.warnung)

        bb = QDialogButtonBox()
        bb.addButton(t("Als PDF speichern …", "Save as PDF …"), QDialogButtonBox.ButtonRole.AcceptRole)
        bb.addButton(t("Schließen", "Close"), QDialogButtonBox.ButtonRole.RejectRole)
        bb.accepted.connect(self.speichern_dialog)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

        self._timer = QTimer(self, singleShot=True, interval=120)
        self._timer.timeout.connect(self.aktualisieren)
        for w in (self.titel, self.name, self.klasse):
            w.textChanged.connect(lambda *_: self._timer.start())
        self.massstab.currentIndexChanged.connect(self.aktualisieren)
        self.cb_verdeckt.toggled.connect(self.aktualisieren)
        self._geschnitten: tuple | None = None          # (Ansicht, Lage), Zeichnung mit Schnitt
        self.schnitt.currentIndexChanged.connect(self._schnitt_gewaehlt)
        self.schnitt_lage.valueChanged.connect(self.aktualisieren)
        self._freecad_fertig.connect(self._von_freecad)
        theme.T.changed.connect(lambda *_: self.vorschau.update())
        self.resize(900, 800)

        self._rechnet = False
        if step and step.exists() and freecad:
            arbeit = arbeit or ordner
            if warten:
                self._von_freecad(self._freecad_rechnen(freecad, step, arbeit))
            else:
                self._rechnet = True
                threading.Thread(target=lambda: self._im_hintergrund(freecad, step, arbeit), daemon=True).start()
        self._schnitt_gewaehlt()

    # ------------------------------------------------------------------ FreeCAD
    @staticmethod
    def _freecad_rechnen(cmd: list[str], step: Path, arbeit: Path):
        try:
            return zeichnung.freecad_kanten(cmd, step, arbeit)
        except (zeichnung.ZeichnungFehler, OSError, ValueError) as exc:
            return zeichnung.ZeichnungFehler(str(exc))

    def _im_hintergrund(self, cmd: list[str], step: Path, arbeit: Path):
        ergebnis = self._freecad_rechnen(cmd, step, arbeit)
        try:
            self._freecad_fertig.emit(ergebnis)
        except RuntimeError:                           # Fenster schon geschlossen
            pass

    def _von_freecad(self, ergebnis):
        self._rechnet = False
        if isinstance(ergebnis, dict):
            zeichnung.freecad_einsetzen(self.z, ergebnis)
            self._geschnitten = None
        self._fehler = ergebnis if isinstance(ergebnis, Exception) else None
        self.aktualisieren()

    # ------------------------------------------------------------------ Schnitt
    def _schnitt_gewaehlt(self, *_):
        key = self.schnitt.currentData()
        self.schnitt_name.setVisible(bool(key))
        self.schnitt_lage.setVisible(bool(key))
        if key:
            lo, hi = zeichnung_schnitt.grenzen(self.z, key)
            self.schnitt_name.setText(t(f"bei {zeichnung_schnitt.ACHSE[key]} =", f"at {zeichnung_schnitt.ACHSE[key]} ="))
            self.schnitt_lage.blockSignals(True)
            self.schnitt_lage.setDecimals(1 if hi - lo >= 5 else 2)
            self.schnitt_lage.setSingleStep(1.0 if hi - lo >= 20 else 0.1)
            self.schnitt_lage.setRange(lo, hi)
            self.schnitt_lage.setValue(zeichnung_schnitt.vorschlag(self.z, key))
            self.schnitt_lage.blockSignals(False)
        self.aktualisieren()

    def _mit_schnitt(self) -> zeichnung.Zeichnung:
        """Die Zeichnung, wie sie aufs Blatt kommt. Geschnitten wird nur neu, wenn sich etwas geändert hat."""
        self._schnittfehler = ""
        key = self.schnitt.currentData()
        if not key:
            return self.z
        lage = self.schnitt_lage.value()
        ideal = zeichnung_schnitt.vorschlag(self.z, key)
        if abs(lage - ideal) <= 0.5 * 10 ** -self.schnitt_lage.decimals() + 1e-9:       # im Feld nur gerundet
            lage = ideal
        if self._geschnitten is None or self._geschnitten[0] != (key, lage):
            try:
                self._geschnitten = ((key, lage), zeichnung_schnitt.schneiden(self.z, key, lage))
            except zeichnung.ZeichnungFehler as exc:
                self._schnittfehler = str(exc)
                return self.z
        return self._geschnitten[1]

    # ------------------------------------------------------------------ Anzeigen
    def aktualisieren(self, *_):
        z = self.gezeichnet = self._mit_schnitt()
        z.titel, z.name, z.klasse = self.titel.text().strip(), self.name.text().strip(), self.klasse.text().strip()
        z.verdeckte = self.cb_verdeckt.isChecked()
        self.blatt = zeichnung.anordnen(z, self.massstab.currentData() or None)
        self.vorschau.zeige(z, self.blatt)
        b, tiefe, h = z.masse
        quelle = (t("genaue Kanten aus FreeCAD", "exact edges from FreeCAD") if z.quelle == "freecad" else
                  t("Kanten aus dem Dreiecksnetz – genaue Kanten aus FreeCAD werden gerechnet …",
                    "edges from the triangle mesh – calculating exact edges with FreeCAD …") if self._rechnet else
                  t("Kanten aus dem Dreiecksnetz", "edges from the triangle mesh"))
        if z.quelle == "freecad" and z.schnitt is not None:
            quelle += t(" (Schnitt aus dem Dreiecksnetz)", " (section from the triangle mesh)")
        kreise = sum(len(a.kreise) for a in z.ansichten.values())
        lage = self.blatt.lage
        masse = (sum(len(teile) for reihen in lage.texte.values() for teile in reihen)
                 + sum(1 for sch in lage.schilder.values() for sc in sch if sc.spitze is not None)
                 + sum(len(w) for w in lage.winkel.values())) if lage else 0
        self.info.setText(t(f"Teil: {zeichnung.zahl(b)} × {zeichnung.zahl(tiefe)} × {zeichnung.zahl(h)} mm (B × T × H) · "
                            f"Maßstab {zeichnung.massstab_text(self.blatt.s)} · "
                            f"{kreise} Kreis{'e' if kreise != 1 else ''} · {masse} Maß{'e' if masse != 1 else ''} · "
                            f"{quelle}",
                            f"Part: {zeichnung.zahl(b)} × {zeichnung.zahl(tiefe)} × {zeichnung.zahl(h)} mm (W × D "
                            f"× H) · scale {zeichnung.massstab_text(self.blatt.s)} · {kreise} "
                            f"circle{'s' if kreise != 1 else ''} · {masse} dimension{'s' if masse != 1 else ''} · "
                            f"{quelle}"))
        hinweise = []
        if not self.blatt.passt:
            hinweise.append(t(f"Im Maßstab {zeichnung.massstab_text(self.blatt.s)} passen die Ansichten nicht aufs "
                              "Blatt. Einen kleineren Maßstab wählen oder „Automatisch“.",
                              f"At a scale of {zeichnung.massstab_text(self.blatt.s)} the views do not fit on the "
                              "sheet. Choose a smaller scale or “Automatic”."))
        if getattr(self, "_fehler", None) is not None:
            hinweise.append(t("FreeCAD konnte die genauen Kanten nicht rechnen, deshalb stammen sie aus dem "
                              "Dreiecksnetz (Rundungen sind dann leicht eckig).",
                              "FreeCAD could not calculate the exact edges, so they come from the triangle mesh "
                              "(curves then look slightly angular)."))
        if self._schnittfehler:
            hinweise.append(self._schnittfehler)
        self.warnung.setText("⚠ " + "<br>⚠ ".join(html.escape(h) for h in hinweise))
        self.warnung.setVisible(bool(hinweise))

    # ------------------------------------------------------------------ Speichern
    def speichern(self, pfad: Path) -> Path:
        """Ohne Rückfragen als PDF speichern (auch für den Selbsttest)."""
        self.aktualisieren()
        return zeichnung.speichere_pdf(self.gezeichnet, self.blatt, Path(pfad).with_suffix(".pdf"))

    def speichern_dialog(self):
        s = QSettings()
        s.setValue("zeichnung/verdeckte", self.cb_verdeckt.isChecked())
        if self.name.text().strip():
            s.setValue("abgabe/name", self.name.text().strip())
        if self.klasse.text().strip():
            s.setValue("abgabe/klasse", self.klasse.text().strip())
        self.ordner.mkdir(parents=True, exist_ok=True)
        pfad, _ = QFileDialog.getSaveFileName(self, t("Technische Zeichnung speichern", "Save technical drawing"),
                                              str(self.ordner / t(f"{self.dateiname}_Zeichnung.pdf",
                                                                  f"{self.dateiname}_drawing.pdf")),
                                              t("PDF-Datei (*.pdf)", "PDF file (*.pdf)"))
        if not pfad:
            return
        try:
            self.gespeichert = self.speichern(Path(pfad))
        except (OSError, zeichnung.ZeichnungFehler) as exc:
            QMessageBox.warning(self, t("Technische Zeichnung",
                                        "Technical drawing"), t(f"Die PDF-Datei konnte nicht gespeichert werden:\n\n{exc}",
                                                                f"The PDF file could not be saved:\n\n{exc}"))
            return
        box = QMessageBox(self)
        box.setWindowTitle(t("Technische Zeichnung", "Technical drawing"))
        box.setIcon(QMessageBox.Icon.Information)
        box.setText(t(f"<b>Gespeichert.</b><br><br>{html.escape(str(self.gespeichert))}<br><br>Zum Ausdrucken in "
                      "Originalgröße beim Drucken „Tatsächliche Größe“ (100 %) wählen, nicht „An Seite anpassen“ – "
                      "sonst stimmt der Maßstab nicht.",
                      f"<b>Saved.</b><br><br>{html.escape(str(self.gespeichert))}<br><br>To print at original "
                      "size, choose “Actual size” (100 %) when printing, not “Fit to page” – otherwise the scale "
                      "is wrong."))
        b_open = box.addButton(t("PDF öffnen", "Open PDF"), QMessageBox.ButtonRole.ActionRole)
        b_folder = box.addButton(t("Ordner öffnen", "Open folder"), QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Ok)
        box.exec()
        if box.clickedButton() is b_open:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.gespeichert)))
        elif box.clickedButton() is b_folder:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.gespeichert.parent)))
        self.accept()
