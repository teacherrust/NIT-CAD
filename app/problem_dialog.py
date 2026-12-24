"""Fenster „Problem melden“: Bericht mit Version, System und Meldung zum Kopieren oder für GitHub (Inhalt: problem.py)."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton,
                               QVBoxLayout)

import problem
import theme
import updater
from config import TOOL_KINDS, TOOL_NAMES
from sprache import t


class ProblemDialog(QDialog):
    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setWindowTitle(t("Problem melden", "Report a problem"))
        lay = QVBoxLayout(self)
        intro = QLabel(t("NIT-CAD stellt alles zusammen, was zum Helfen nötig ist. <b>Es wird nichts von selbst verschickt:</b> "
                         "Du kopierst den Bericht oder öffnest damit die Problem-Seite auf GitHub.",
                         "NIT-CAD puts together everything that is needed to help. <b>Nothing is sent automatically:</b> you "
                         "copy the report or open the issues page on GitHub with it."))
        intro.setWordWrap(True)
        lay.addWidget(intro)
        lay.addWidget(QLabel(t("<b>Was ist passiert?</b> Was hast du gemacht, was sollte passieren?",
                               "<b>What happened?</b> What did you do, what should have happened?")))
        self.beschreibung = QPlainTextEdit()
        self.beschreibung.setTabChangesFocus(True)
        self.beschreibung.setMaximumHeight(90)
        lay.addWidget(self.beschreibung)
        row = QHBoxLayout()
        self.mit_log = QCheckBox(t("Meldungen beilegen", "Include the messages"))
        self.mit_log.setChecked(True)
        self.mit_code = QCheckBox(t("Code beilegen", "Include the code"))
        row.addWidget(self.mit_log)
        row.addWidget(self.mit_code)
        row.addStretch(1)
        lay.addLayout(row)
        lay.addWidget(QLabel(t("<b>Das kommt dazu.</b> Namen, Ordner und Schlüssel hat NIT-CAD entfernt. Lies es "
                               "trotzdem kurz durch; du kannst alles ändern.",
                               "<b>This is added.</b> NIT-CAD has removed names, folders and keys. Have a quick look "
                               "all the same; you can change everything.")))
        self.text = QPlainTextEdit()
        self.text.setFont(win.editor.font())
        self.text.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        lay.addWidget(self.text, 1)
        self.hinweis = QLabel(t("Berichte auf GitHub sind öffentlich, und man braucht dort ein Konto. Ohne Konto: Bericht "
                                "kopieren und der Lehrkraft geben.",
                                "Reports on GitHub are public, and you need an account there. Without an account: copy the "
                                "report and give it to your teacher."))
        self.hinweis.setWordWrap(True)
        theme.style(self.hinweis, "color:$muted")
        lay.addWidget(self.hinweis)
        bb = QDialogButtonBox()
        self.b_copy = QPushButton(t("📋 Bericht kopieren", "📋 Copy report"))
        self.b_copy.clicked.connect(self.kopieren)
        self.b_github = QPushButton(t("Auf GitHub melden …", "Report on GitHub …"))
        self.b_github.clicked.connect(self.github)
        bb.addButton(self.b_copy, QDialogButtonBox.ButtonRole.ActionRole)
        bb.addButton(self.b_github, QDialogButtonBox.ButtonRole.ActionRole)
        bb.addButton(t("Schließen", "Close"), QDialogButtonBox.ButtonRole.RejectRole)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.resize(760, 680)
        self._geheim = tuple(win.onshape_store.keys() or ())      # nur, um sie aus dem Bericht zu entfernen
        self.mit_log.toggled.connect(self._neu)
        self.mit_code.toggled.connect(self._neu)
        self._neu()
        self.beschreibung.setFocus()

    # ------------------------------------------------------------------ Bericht
    def _angaben(self) -> list[tuple[str, str]]:
        win, schirm = self.win, self.screen()
        tools = win.tool_map()
        gefunden = ", ".join(tools[k].label for k in TOOL_KINDS if tools[k].ok) or t("keine", "none")
        fehlt = ", ".join(TOOL_NAMES[k] for k in TOOL_KINDS if not tools[k].ok)
        res = win.st.last_result
        return [(t("Art", "Type"), updater.install_kind()),
                (t("Reiter", "Tab"), win.mode.title),
                (t("CAD-Programme", "CAD programs"), gefunden + (t(f" (nicht gefunden: {fehlt})", f" (not found: {fehlt})")
                                                                 if fehlt else "")),
                ("Onshape", t("eingerichtet", "set up") if win.onshape.configured else t("nicht eingerichtet", "not set up")),
                (t("Bildschirm", "Screen"), f"{schirm.size().width()} × {schirm.size().height()}, "
                                            f"{round(schirm.devicePixelRatio() * 100)} %"),
                ("software_webgl", t("an", "on") if win.cfg.get("software_webgl") else ""),
                (t("Letzte Berechnung", "Last build"), "" if res is None else f"OK, {res.seconds:.1f} s" if res.ok else
                    t("Fehler", "error"))]

    def _ordner(self) -> dict[str, str]:
        return {str(Path(self.win.work_dir)): t("<Arbeitsordner>", "<working folder>"),
                str(self.win.data_dir): t("<Datenordner>", "<data folder>")}

    def _meldung(self) -> str:
        res = self.win.st.last_result
        return res.summary() if res is not None and not res.ok and not res.cancelled else ""

    def _neu(self):
        win = self.win
        mit_log, mit_code = self.mit_log.isChecked(), self.mit_code.isChecked()
        self.text.setPlainText(problem.technik(
            self._angaben(), self._meldung() if mit_log else "", win.log.toPlainText() if mit_log else "",
            win.editor.toPlainText() if mit_code else "", win.mode.fence, self._ordner(), self._geheim))

    def bericht(self) -> str:
        return problem.bericht(self.beschreibung.toPlainText(), self.text.toPlainText())

    def kopieren(self):
        text = self.bericht()
        self.win._ignore_clip = text             # enthält vielleicht Code: nicht als neuen Code übernehmen
        QGuiApplication.clipboard().setText(text)
        self.win._status(t("Bericht kopiert", "Report copied"), 5000)
        self.b_copy.setText(t("✔ Kopiert", "✔ Copied"))

    def github(self):
        """Bericht kopieren (falls er nicht in die Adresse passt) und die ausgefüllte Problem-Seite im Browser öffnen."""
        self.kopieren()
        meldung = problem.anonym(self._meldung(), self._ordner(), self._geheim)
        url, _passt = problem.issue_url(problem.titel(self.beschreibung.toPlainText(), meldung), self.bericht())
        QDesktopServices.openUrl(QUrl.fromEncoded(url.encode("ascii")))
