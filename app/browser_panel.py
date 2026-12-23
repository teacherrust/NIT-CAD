"""Rechter Bereich, Knopf „Browser“: ein normaler Browser mit Adresszeile.

Er nutzt dasselbe Browser-Profil wie der KI-Chat: Anmeldungen bleiben erhalten, Downloads landen im
Download-Ordner von NIT-CAD und an Codeblöcken von Webseiten (z. B. Tutorials) erscheint ebenfalls der Knopf
„▶ In CAD übernehmen“.
"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import quote_plus

from PySide6.QtCore import QUrl, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QProgressBar, QToolButton, QVBoxLayout, QWidget

import theme
from chat_panel import ChatPage
from PySide6.QtWebEngineWidgets import QWebEngineView
from sprache import datei, t

START_PAGE = datei(Path(__file__).resolve().parent / "anleitung", "browser_start.html")
SEARCH = "https://duckduckgo.com/?q="


class BrowserView(QWebEngineView):
    def __init__(self, profile, token, parent=None):
        super().__init__(parent)
        self.setPage(ChatPage(profile, token, self))

    def createWindow(self, wintype):
        return self     # Links „in neuem Fenster“ im selben Browser öffnen


def to_url(text: str) -> QUrl:
    text = text.strip()
    if not text:
        return QUrl()
    if "://" in text or text.startswith(("about:", "file:")):
        return QUrl(text)
    if " " not in text and "." in text and not text.endswith("."):
        return QUrl("https://" + text)
    return QUrl(SEARCH + quote_plus(text))


class BrowserPanel(QWidget):
    code_received = Signal(str)

    def __init__(self, profile, token: str, parent=None):
        super().__init__(parent)
        self.view = BrowserView(profile, token, self)
        self.view.page().code_received.connect(self.code_received)

        bar = QHBoxLayout()
        bar.setContentsMargins(4, 4, 4, 2)
        bar.setSpacing(2)

        def tb(text, tip, slot):
            b = QToolButton()
            b.setText(text)
            b.setToolTip(tip)
            b.setAutoRaise(True)
            b.clicked.connect(slot)
            bar.addWidget(b)
            return b
        tb("◀", t("Zurück", "Back"), self.view.back)
        tb("▶", t("Vorwärts", "Forward"), self.view.forward)
        tb("⟳", t("Neu laden", "Reload"), self.view.reload)
        tb("⌂", t("Startseite mit nützlichen Links", "Start page with useful links"), self.go_home)
        self.address = QLineEdit()
        self.address.setPlaceholderText(t("Adresse eingeben oder suchen (DuckDuckGo) …",
                                          "Enter an address or search (DuckDuckGo) …"))
        self.address.setClearButtonEnabled(True)
        self.address.returnPressed.connect(lambda: self.open(self.address.text()))
        bar.addWidget(self.address, 1)
        self.progress = QProgressBar()
        self.progress.setMaximumHeight(3)
        self.progress.setTextVisible(False)
        theme.style(self.progress, "QProgressBar{border:none;background:transparent}"
                                   "QProgressBar::chunk{background:$accent}")
        self.progress.hide()

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addLayout(bar)
        lay.addWidget(self.progress)
        lay.addWidget(self.view, 1)

        self.view.urlChanged.connect(self._url_changed)
        self.view.loadStarted.connect(lambda: (self.progress.setValue(0), self.progress.show()))
        self.view.loadProgress.connect(self.progress.setValue)
        self.view.loadFinished.connect(lambda _ok: self.progress.hide())
        QShortcut(QKeySequence("Ctrl+L"), self, activated=lambda: (self.address.setFocus(), self.address.selectAll()))
        self._started = False

    def ensure_started(self):
        if not self._started:
            self._started = True
            self.go_home()

    def go_home(self):
        self.view.load(QUrl.fromLocalFile(str(START_PAGE)))

    def open(self, text_or_url):
        url = text_or_url if isinstance(text_or_url, QUrl) else to_url(text_or_url)
        if url.isValid() and not url.isEmpty():
            self._started = True
            self.view.load(url)
            self.view.setFocus()

    def _url_changed(self, url: QUrl):
        self.address.setText("" if url.isLocalFile() else url.toString())
