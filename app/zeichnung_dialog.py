"""Fenster „Technische Zeichnung“: drei Ansichten mit Maßen, Schriftfeld ausfüllen, als PDF speichern."""
from __future__ import annotations

import html
import threading
from pathlib import Path

from PySide6.QtCore import QRectF, QSettings, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QPainter
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
                               QHBoxLayout, QLabel, QLineEdit, QMessageBox, QVBoxLayout, QWidget)

import laser
import theme
import zeichnung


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
        self.setWindowTitle("Technische Zeichnung (PDF)")
        self.ordner = ordner
        self.dateiname = titel
        self.gespeichert: Path | None = None
        s = QSettings()
        self.z = zeichnung.aus_netz(laser.lade_stl(stl), titel)     # Fehler meldet der Aufrufer
        self.z.name = s.value("abgabe/name", "", type=str)
        self.z.klasse = s.value("abgabe/klasse", "", type=str)

        lay = QVBoxLayout(self)
        intro = QLabel("Drei Ansichten nach DIN, wie im Technikunterricht: <b>Vorderansicht</b>, darunter die "
                       "<b>Draufsicht</b>, rechts daneben die <b>Seitenansicht von links</b> (Projektionsmethode 1). "
                       "Mit Gesamtmaßen und Durchmessern; Lagemaße von Bohrungen ergänzt du von Hand. "
                       "Verdeckte Kanten sind gestrichelt, Mittellinien strichpunktiert.")
        intro.setWordWrap(True)
        lay.addWidget(intro)

        form = QFormLayout()
        self.titel = QLineEdit(titel)
        self.name = QLineEdit(self.z.name)
        self.name.setPlaceholderText("Vor- und Nachname")
        self.klasse = QLineEdit(self.z.klasse)
        self.klasse.setPlaceholderText("z. B. 9b")
        self.klasse.setMaximumWidth(120)
        zeile = QHBoxLayout()
        zeile.addWidget(self.name, 1)
        zeile.addWidget(QLabel("Klasse:"))
        zeile.addWidget(self.klasse)
        form.addRow("Benennung:", self.titel)
        form.addRow("Gezeichnet:", zeile)
        zeile2 = QHBoxLayout()
        self.massstab = QComboBox()
        self.massstab.addItem("Automatisch", 0.0)
        for m in zeichnung.MASSSTAEBE:
            self.massstab.addItem(zeichnung.massstab_text(m), m)
        self.massstab.setToolTip("Automatisch: der größte genormte Maßstab, bei dem alles aufs Blatt passt")
        self.cb_verdeckt = QCheckBox("verdeckte Kanten (gestrichelt)")
        self.cb_verdeckt.setChecked(s.value("zeichnung/verdeckte", True, type=bool))
        zeile2.addWidget(self.massstab)
        zeile2.addSpacing(16)
        zeile2.addWidget(self.cb_verdeckt)
        zeile2.addStretch(1)
        form.addRow("Maßstab:", zeile2)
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
        bb.addButton("Als PDF speichern …", QDialogButtonBox.ButtonRole.AcceptRole)
        bb.addButton("Schließen", QDialogButtonBox.ButtonRole.RejectRole)
        bb.accepted.connect(self.speichern_dialog)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

        self._timer = QTimer(self, singleShot=True, interval=120)
        self._timer.timeout.connect(self.aktualisieren)
        for w in (self.titel, self.name, self.klasse):
            w.textChanged.connect(lambda *_: self._timer.start())
        self.massstab.currentIndexChanged.connect(self.aktualisieren)
        self.cb_verdeckt.toggled.connect(self.aktualisieren)
        self._freecad_fertig.connect(self._von_freecad)
        theme.T.changed.connect(lambda *_: self.vorschau.update())
        self.resize(900, 760)

        self._rechnet = False
        if step and step.exists() and freecad:
            arbeit = arbeit or ordner
            if warten:
                self._von_freecad(self._freecad_rechnen(freecad, step, arbeit))
            else:
                self._rechnet = True
                threading.Thread(target=lambda: self._im_hintergrund(freecad, step, arbeit), daemon=True).start()
        self.aktualisieren()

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
        self._fehler = ergebnis if isinstance(ergebnis, Exception) else None
        self.aktualisieren()

    # ------------------------------------------------------------------ Anzeigen
    def aktualisieren(self):
        z = self.z
        z.titel, z.name, z.klasse = self.titel.text().strip(), self.name.text().strip(), self.klasse.text().strip()
        z.verdeckte = self.cb_verdeckt.isChecked()
        self.blatt = zeichnung.anordnen(z, self.massstab.currentData() or None)
        self.vorschau.zeige(z, self.blatt)
        b, t, h = z.masse
        quelle = ("genaue Kanten aus FreeCAD" if z.quelle == "freecad" else
                  "Kanten aus dem Dreiecksnetz – genaue Kanten aus FreeCAD werden gerechnet …" if self._rechnet else
                  "Kanten aus dem Dreiecksnetz")
        kreise = sum(len(a.kreise) for a in z.ansichten.values())
        lage = self.blatt.lage
        masse = (sum(len(teile) for reihen in lage.texte.values() for teile in reihen)
                 + sum(1 for sch in lage.schilder.values() for sc in sch if sc.spitze is not None)) if lage else 0
        self.info.setText(f"Teil: {zeichnung.zahl(b)} × {zeichnung.zahl(t)} × {zeichnung.zahl(h)} mm (B × T × H) · "
                          f"Maßstab {zeichnung.massstab_text(self.blatt.s)} · "
                          f"{kreise} Kreis{'e' if kreise != 1 else ''} · {masse} Maß{'e' if masse != 1 else ''} · "
                          f"{quelle}")
        hinweise = []
        if not self.blatt.passt:
            hinweise.append(f"Im Maßstab {zeichnung.massstab_text(self.blatt.s)} passen die Ansichten nicht aufs "
                            "Blatt. Einen kleineren Maßstab wählen oder „Automatisch“.")
        if getattr(self, "_fehler", None) is not None:
            hinweise.append("FreeCAD konnte die genauen Kanten nicht rechnen, deshalb stammen sie aus dem "
                            "Dreiecksnetz (Rundungen sind dann leicht eckig).")
        self.warnung.setText("⚠ " + "<br>⚠ ".join(html.escape(h) for h in hinweise))
        self.warnung.setVisible(bool(hinweise))

    # ------------------------------------------------------------------ Speichern
    def speichern(self, pfad: Path) -> Path:
        """Ohne Rückfragen als PDF speichern (auch für den Selbsttest)."""
        self.aktualisieren()
        return zeichnung.speichere_pdf(self.z, self.blatt, Path(pfad).with_suffix(".pdf"))

    def speichern_dialog(self):
        s = QSettings()
        s.setValue("zeichnung/verdeckte", self.cb_verdeckt.isChecked())
        if self.name.text().strip():
            s.setValue("abgabe/name", self.name.text().strip())
        if self.klasse.text().strip():
            s.setValue("abgabe/klasse", self.klasse.text().strip())
        self.ordner.mkdir(parents=True, exist_ok=True)
        pfad, _ = QFileDialog.getSaveFileName(self, "Technische Zeichnung speichern",
                                              str(self.ordner / f"{self.dateiname}_Zeichnung.pdf"),
                                              "PDF-Datei (*.pdf)")
        if not pfad:
            return
        try:
            self.gespeichert = self.speichern(Path(pfad))
        except (OSError, zeichnung.ZeichnungFehler) as exc:
            QMessageBox.warning(self, "Technische Zeichnung", f"Die PDF-Datei konnte nicht gespeichert werden:\n\n{exc}")
            return
        box = QMessageBox(self)
        box.setWindowTitle("Technische Zeichnung")
        box.setIcon(QMessageBox.Icon.Information)
        box.setText(f"<b>Gespeichert.</b><br><br>{html.escape(str(self.gespeichert))}<br><br>Zum Ausdrucken in "
                    "Originalgröße beim Drucken „Tatsächliche Größe“ (100 %) wählen, nicht „An Seite anpassen“ – "
                    "sonst stimmt der Maßstab nicht.")
        b_open = box.addButton("PDF öffnen", QMessageBox.ButtonRole.ActionRole)
        b_folder = box.addButton("Ordner öffnen", QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Ok)
        box.exec()
        if box.clickedButton() is b_open:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.gespeichert)))
        elif box.clickedButton() is b_folder:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.gespeichert.parent)))
        self.accept()
