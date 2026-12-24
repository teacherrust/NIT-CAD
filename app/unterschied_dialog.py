"""Fenster „Unterschied“: vorher und nachher untereinander, geänderte Zeilen mit − und + und farbig hinterlegt."""
from __future__ import annotations

import html

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QTextBrowser, QVBoxLayout

import theme
from aenderungen import gegenueber
from sprache import t


def als_html(alt: str, neu: str) -> str:
    zeilen = []
    for art, nr, text in gegenueber(alt, neu):
        if art == "…":
            zeilen.append(f"<tr><td></td><td></td><td width='100%' style='color:{theme.c('dim')}'>"
                          + t(f"… {nr} gleiche Zeile{'n' if nr != 1 else ''}", f"… {nr} identical line{'s' if nr != 1 else ''}")
                          + "</td></tr>")
            continue
        farbe = {"-": theme.c("line_err"), "+": theme.c("line_chg")}.get(art, "")
        grund = f" bgcolor='{farbe}'" if farbe else ""
        zeichen = {"-": "−", "+": "+"}.get(art, "&nbsp;")
        zeilen.append(f"<tr{grund}><td align='right' width='45' style='color:{theme.c('gutter_text')}'>{nr}</td>"
                      f"<td width='30'><b>&nbsp;{zeichen}&nbsp;</b></td><td width='100%' style='white-space:pre'>{html.escape(text) or '&nbsp;'}</td></tr>")
    return ("<table cellspacing='0' cellpadding='2' width='100%'>" + "".join(zeilen) + "</table>")


class UnterschiedDialog(QDialog):
    def __init__(self, parent, titel: str, alt: str, neu: str, schrift: QFont):
        super().__init__(parent)
        self.setWindowTitle(titel)
        lay = QVBoxLayout(self)
        gleich = [z.rstrip() for z in alt.rstrip().splitlines()] == [z.rstrip() for z in neu.rstrip().splitlines()]
        kopf = QLabel(t("Beide Fassungen sind gleich.", "Both versions are the same.") if gleich else
                      t("<b>−</b> (rot) stand vorher da, <b>+</b> (blau) steht jetzt da.",
                        "<b>−</b> (red) was there before, <b>+</b> (blue) is there now."))
        lay.addWidget(kopf)
        self.text = QTextBrowser()
        self.text.setFont(schrift)
        self.text.setLineWrapMode(QTextBrowser.LineWrapMode.NoWrap)
        self.text.setHtml(als_html(alt, neu))
        lay.addWidget(self.text, 1)
        bb = QDialogButtonBox()
        bb.addButton(t("Schließen", "Close"), QDialogButtonBox.ButtonRole.RejectRole)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.resize(820, 560)
