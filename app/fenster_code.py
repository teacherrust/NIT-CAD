"""Rund um den Code: Schriftgröße (Beamer), „Das hat die KI geändert“ und der Unterschied zwischen zwei Fassungen."""
from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

import theme
from aenderungen import vergleiche
from config import save_config
from sprache import t
from unterschied_dialog import UnterschiedDialog

KI_QUELLEN = ("Chat", "Browser", "Einfügen")      # Code von außen: zeigen, was daran neu ist


class CodeMixin:
    """Teil von MainWindow (main.py); nutzt dessen Attribute."""

    # ------------------------------------------------------------------ Schriftgröße
    def _setup_font_size(self):
        self._font_timer = QTimer(self, singleShot=True, interval=800)     # nicht bei jedem Rad-Schritt speichern
        self._font_timer.timeout.connect(self._save_font_size)
        self.editor.set_font_size(self._cfg_font_size())
        self.log.setFont(self.editor.font())
        self.editor.font_size_changed.connect(self._on_font_size)
        for seq, tun in (("Ctrl++", 1), ("Ctrl+=", 1), ("Ctrl+-", -1), ("Ctrl+0", 0)):
            QShortcut(QKeySequence(seq), self, activated=lambda d=tun: self.change_font_size(d))

    def _cfg_font_size(self) -> int:
        try:
            return int(self.cfg.get("code_schrift", self.editor.SCHRIFT))
        except (TypeError, ValueError):
            return self.editor.SCHRIFT

    def change_font_size(self, schritt: int):
        """Schrift im Code größer (+1), kleiner (−1) oder wie eingestellt vom Werk aus (0)."""
        self.editor.set_font_size(self.editor.font().pointSize() + schritt if schritt else self.editor.SCHRIFT)

    def _on_font_size(self, punkt: int):
        self.log.setFont(self.editor.font())
        self.cfg["code_schrift"] = punkt
        self._status(t(f"Schrift im Code: {punkt} Punkt (Strg+0: normal)", f"Font in the code: {punkt} pt (Ctrl+0: normal)"),
                     3000)
        self._font_timer.start()

    def _save_font_size(self):
        if "_config_error" not in self.cfg:
            save_config(self.cfg)

    # ------------------------------------------------------------------ Was hat die KI geändert?
    def _build_change_bar(self) -> QWidget:
        bar = self.change_bar = QWidget()
        theme.style(bar, "background:$info_bg; border-bottom:1px solid $info_border;")
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(8, 3, 6, 3)
        self.change_label = QLabel()
        self.change_label.setWordWrap(True)
        theme.style(self.change_label, "color:$info_text; border:none;")
        lay.addWidget(self.change_label, 1)
        for text, tip, tun in (
                (t("▼ Nächste", "▼ Next"), t("Zur nächsten geänderten Stelle springen", "Jump to the next change"),
                 self.editor.next_change),
                (t("Vorher / Nachher", "Before / after"),
                 t("Alten und neuen Code vergleichen", "Compare the old and the new code"), self.show_changes),
                ("✕", t("Markierungen ausblenden", "Hide the marks"), self.clear_changes)):
            b = QPushButton(text)
            b.setToolTip(tip)
            theme.style(b, "background:$btn_bg; color:$text; border:1px solid $info_border; padding:2px 9px;")
            b.clicked.connect(lambda _=False, tun=tun: tun())
            lay.addWidget(b)
        bar.hide()
        return bar

    def _mark_changes(self, alt: str, source: str):
        """Nach dem Übernehmen von Code: Zeilen markieren, die anders sind als vorher."""
        neu = self.editor.toPlainText()
        self.editor.set_changes(vergleiche(alt, neu) if source in KI_QUELLEN else None, alt)
        self._show_change_bar()

    def _show_change_bar(self):
        ae = self.editor.changes
        if ae is None:
            self.change_bar.hide()
            return
        anders, neu, weg = ae.zahlen
        teile = []
        if anders:
            teile.append(t(f"{anders} {'Zeile' if anders == 1 else 'Zeilen'} geändert",
                           f"{anders} {'line' if anders == 1 else 'lines'} changed"))
        if neu:
            teile.append(t(f"{neu} neu", f"{neu} new"))
        if weg:
            teile.append(t(f"{weg} gelöscht", f"{weg} deleted"))
        self.change_label.setText(t("<b>Das ist neu im Code</b> (blau markiert): ", "<b>What is new in the code</b> (marked "
                                    "blue): ") + " · ".join(teile))
        self.change_bar.show()

    def clear_changes(self):
        self.editor.set_changes(None)
        self._show_change_bar()

    def show_changes(self):
        ae = self.editor.changes
        if ae:
            self._show_difference(t("Das ist neu im Code", "What is new in the code"), ae.alt, self.editor.toPlainText())

    def _check_changes(self):
        """Nach Strg+Z steht wieder der alte Code da: Dann gibt es nichts mehr zu markieren."""
        ae = self.editor.changes
        if ae and ae.alt.strip() == self.editor.toPlainText().strip():
            self.clear_changes()

    def _show_difference(self, titel: str, alt: str, neu: str):
        dlg = UnterschiedDialog(self, titel, alt, neu, self.editor.font())
        dlg.exec()
        dlg.deleteLater()

    # ------------------------------------------------------------------ Verlauf
    def _version_before(self, v):
        """Die Fassung davor aus demselben Reiter (oder None)."""
        davor = [x for x in self.history.versions if x.lang == v.lang and x.nr < v.nr]
        return davor[-1] if davor else None

    def compare_version(self, v, mit_editor: bool = False):
        """Verlauf, Rechtsklick: Unterschied zur Fassung davor oder zum Code, der jetzt im Editor steht."""
        code = self.history.code_of(v)
        if mit_editor:
            self._show_difference(t(f"Unterschied: v{v.nr} → Code im Editor", f"Difference: v{v.nr} → code in the editor"),
                                  code, self.editor.toPlainText())
            return
        davor = self._version_before(v)
        if davor:
            self._show_difference(t(f"Unterschied: v{davor.nr} → v{v.nr}", f"Difference: v{davor.nr} → v{v.nr}"),
                                  self.history.code_of(davor), code)
