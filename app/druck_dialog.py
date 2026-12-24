"""Fenster „Druck-Check“: Hinweise zum Modell, Gewicht und Filament, dazu Drucker und Material (Rechnung: druckcheck.py).

Das Fenster bleibt neben der 3D-Ansicht offen, damit man das Modell drehen und die orange markierten Überhänge sehen kann.
"""
from __future__ import annotations

import html

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout, QGroupBox,
                               QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout, QWidget)

import druckcheck
import theme
from sprache import t

ZEICHEN = {"ok": ("✔", "green"), "info": ("ℹ", "blue"), "warnung": ("⚠", "orange")}


class DruckDialog(QDialog):
    an_slicer = Signal()                  # Knopf „An … übergeben“

    def __init__(self, parent, titel: str, geometrie: druckcheck.Geometrie, cfg: dict, slicer_name: str, viewer):
        super().__init__(parent)
        self.setWindowTitle(t("Druck-Check", "Print check"))
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.geometrie, self.cfg, self.viewer = geometrie, cfg, viewer
        self.ergebnis: druckcheck.Ergebnis | None = None
        self._bett_bestaetigt = bool(cfg.get("druckbett"))       # erst merken, wenn jemand den Drucker gewählt hat
        e = druckcheck.Einstellung.aus_config(cfg)
        lay = QVBoxLayout(self)
        kopf = QLabel(t(f"<b>Lässt sich „{html.escape(titel)}“ so drucken?</b>",
                        f"<b>Can “{html.escape(titel)}” be printed like this?</b>") if titel else
                      t("<b>Lässt sich das Modell so drucken?</b>", "<b>Can the model be printed like this?</b>"))
        kopf.setWordWrap(True)
        lay.addWidget(kopf)
        self.liste = QLabel()
        self.liste.setWordWrap(True)
        self.liste.setTextFormat(Qt.TextFormat.RichText)
        self.liste.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self.liste.linkActivated.connect(viewer.set_view)
        theme.style(self.liste, "background:$panel_bg; border:1px solid $panel_border; border-radius:6px; padding:6px;")
        lay.addWidget(self.liste)

        box = QGroupBox(t("Drucker und Material", "Printer and material"))
        f = QFormLayout(box)
        self.frage = QLabel(t("<b>Welcher Drucker ist es?</b> Bitte einmal wählen, NIT-CAD merkt ihn sich.",
                              "<b>Which printer is it?</b> Please choose once, NIT-CAD will remember it."))
        self.frage.setWordWrap(True)
        self.frage.setVisible(not cfg.get("druckbett"))
        f.addRow(self.frage)
        self.drucker = QComboBox()
        self.drucker.setPlaceholderText(t("bitte wählen", "please choose"))
        self.drucker.addItem(t("Anderer Drucker (Maße unten eintragen)", "Other printer (enter the size below)"), None)
        for name, masse in druckcheck.DRUCKER:
            self.drucker.addItem(name, masse)
        f.addRow(t("Drucker:", "Printer:"), self.drucker)
        zeile = QWidget()
        zl = QHBoxLayout(zeile)
        zl.setContentsMargins(0, 0, 0, 0)
        self.bett = []
        for v in e.bett:
            s = QDoubleSpinBox()
            s.setRange(10, 5000)
            s.setDecimals(0)
            s.setValue(v)
            s.setSuffix(" mm")
            if self.bett:
                zl.addWidget(QLabel("×"))
            zl.addWidget(s)
            self.bett.append(s)
        zl.addStretch(1)
        zeile.setToolTip(t("Breite, Tiefe und Höhe, die der Drucker bedrucken kann",
                           "Width, depth and height that the printer can print"))
        f.addRow(t("Druckbett und Höhe:", "Print bed and height:"), zeile)
        zeile = QWidget()
        zl = QHBoxLayout(zeile)
        zl.setContentsMargins(0, 0, 0, 0)
        self.material = QComboBox()
        self.material.addItems(list(druckcheck.MATERIAL))
        self.material.setCurrentText(e.material)
        self.fuellung = QSpinBox()
        self.fuellung.setRange(0, 100)
        self.fuellung.setSingleStep(5)
        self.fuellung.setValue(e.fuellung)
        self.fuellung.setSuffix(" %")
        zl.addWidget(self.material)
        zl.addWidget(QLabel(t("  Füllung:", "  Infill:")))
        zl.addWidget(self.fuellung)
        zl.addStretch(1)
        f.addRow(t("Material:", "Material:"), zeile)
        lay.addWidget(box)

        self.immer = QCheckBox(t("Vor dem Slicer immer prüfen (bei Warnungen erscheint dieses Fenster)",
                                 "Always check before the slicer (this window appears if there are warnings)"))
        self.immer.setChecked(bool(cfg.get("druckcheck", True)))
        lay.addWidget(self.immer)
        lay.addStretch(1)
        bb = QDialogButtonBox()
        self.b_slicer = QPushButton(t(f"🖨 An {slicer_name} übergeben", f"🖨 Pass to {slicer_name}") if slicer_name else
                                    t("🖨 Im Slicer öffnen", "🖨 Open in the slicer"))
        self.b_slicer.clicked.connect(self._an_slicer)
        bb.addButton(self.b_slicer, QDialogButtonBox.ButtonRole.ActionRole)
        bb.addButton(t("Schließen", "Close"), QDialogButtonBox.ButtonRole.RejectRole)
        bb.rejected.connect(self.close)
        lay.addWidget(bb)
        self._drucker_zeigen()
        self.drucker.activated.connect(self._drucker_gewaehlt)
        for s in self.bett:
            s.valueChanged.connect(self._bett_geaendert)
        self.material.currentIndexChanged.connect(self.rechne)
        self.fuellung.valueChanged.connect(self.rechne)
        self.rechne()
        self.viewer.mark_triangles(geometrie.markiert)
        self.setMinimumWidth(520)

    # ------------------------------------------------------------------ Drucker
    def _masse(self) -> tuple[float, float, float]:
        return tuple(s.value() for s in self.bett)

    def _drucker_zeigen(self):
        """Den Drucker mit diesen Maßen auswählen (gibt es zwei gleiche, bleibt der gewählte)."""
        masse = self._masse()
        if self.drucker.currentData() == masse:
            return
        self.drucker.setCurrentIndex(next((i for i in range(1, self.drucker.count()) if self.drucker.itemData(i) == masse), 0)
                                     if self.cfg.get("druckbett") else -1)

    def _drucker_gewaehlt(self, index: int):
        self._bett_bestaetigt = True
        masse = self.drucker.itemData(index)
        if masse:
            for s, v in zip(self.bett, masse):
                s.blockSignals(True)
                s.setValue(v)
                s.blockSignals(False)
        self.rechne()

    def _bett_geaendert(self):
        self._bett_bestaetigt = True
        masse = self._masse()
        self.drucker.setCurrentIndex(next((i for i in range(1, self.drucker.count()) if self.drucker.itemData(i) == masse), 0))
        self.rechne()

    # ------------------------------------------------------------------ Ergebnis
    def einstellung(self) -> druckcheck.Einstellung:
        return druckcheck.Einstellung(self._masse(), self.material.currentText(), self.fuellung.value())

    def rechne(self):
        e = self.einstellung()
        r = self.ergebnis = druckcheck.bewerte(self.geometrie, e)
        zeilen = []
        for h in r.hinweise:
            zeichen, farbe = ZEICHEN[h.art]
            zeilen.append(f"<tr><td style='color:{theme.c(farbe)}; padding-right:8px'><b>{zeichen}</b></td>"
                          f"<td style='padding-bottom:5px'>{html.escape(h.text)}</td></tr>")
        if self.geometrie.markiert:
            zeilen.append(f"<tr><td></td><td style='color:{theme.c('muted')}; padding-bottom:5px'>"
                          + t("Die Überhänge sind im 3D-Bild orange. <a href='unten'>Von unten zeigen</a>",
                              "The overhangs are orange in the 3D view. <a href='unten'>Show from below</a>") + "</td></tr>")
        zeilen.append(f"<tr><td style='padding-right:8px'>⚖</td><td><b>{html.escape(druckcheck.verbrauch_text(r, e))}</b> "
                      f"<span style='color:{theme.c('muted')}'>"
                      + t("(geschätzt, ohne Stützen)", "(estimate, without supports)") + "</span></td></tr>")
        self.liste.setText("<table cellspacing='0' cellpadding='0'>" + "".join(zeilen) + "</table>")

    # ------------------------------------------------------------------ Schließen
    def merken(self):
        """Die Angaben in cfg übernehmen; gespeichert werden sie vom Hauptfenster."""
        if self._bett_bestaetigt:
            self.cfg["druckbett"] = [int(v) for v in self._masse()]
        self.cfg["druck_material"] = self.material.currentText()
        self.cfg["druck_fuellung"] = self.fuellung.value()
        self.cfg["druckcheck"] = self.immer.isChecked()

    def _an_slicer(self):
        self._bett_bestaetigt = True              # gesehen und weitergemacht: nicht beim nächsten Mal wieder fragen
        self.accept()
        self.an_slicer.emit()

    def done(self, r):                            # jeder Weg hinaus: Knopf, Esc, ✕
        self.merken()
        self.viewer.mark_triangles([])
        super().done(r)
