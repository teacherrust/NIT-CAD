"""Rechter Bereich, Knopf „Anleitung“: bebilderte Anleitungen (HTML im Ordner app/anleitung).

Links der Form  nitcad:aktion/wert  lösen Aktionen in NIT-CAD aus, z. B.
  nitcad:beispiel/freecad   Beispiel in den Reiter FreeCAD laden und berechnen
  nitcad:start/solidcraft   Start-Anweisung für SolidCraft in das Chat-Eingabefeld einfügen
  nitcad:reiter/scad        zum Reiter wechseln (freecad, solidcraft, python, scad, onshape)
  nitcad:fem/               unten den Reiter FEM öffnen
  nitcad:hilfe/             Hilfe-Fenster (Programme)
  nitcad:lehrer/0           Lehrkräfte-Vorlage Nr. 0 öffnen
Links auf andere Seiten (href="fem.html#netz") bleiben im Panel, Webseiten öffnen sich im eingebauten Browser.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QUrl, Signal
from PySide6.QtWebEngineCore import QWebEnginePage
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QToolButton, QVBoxLayout, QWidget

import theme

GUIDE_DIR = Path(__file__).resolve().parent / "anleitung"

# Seite, Knopftext
PAGES = [
    ("start", "Start"),
    ("freecad", "FreeCAD"),
    ("solidcraft", "SolidCraft"),
    ("python", "PythonSCAD"),
    ("scad", "OpenSCAD"),
    ("onshape", "Onshape"),
    ("fem", "FEM"),
]


class GuidePage(QWebEnginePage):
    action = Signal(str, str)
    external = Signal(QUrl)

    def acceptNavigationRequest(self, url, nav_type, is_main_frame):
        if url.scheme() == "nitcad":
            what, _, value = url.path().partition("/")
            self.action.emit(what, value)
            return False
        if url.scheme() in ("http", "https"):
            self.external.emit(url)
            return False
        # Link auf eine andere Anleitungsseite (z. B. href="fem.html#netz"): über das Panel öffnen,
        # damit die Knöpfe oben mitgehen
        if (url.isLocalFile() and nav_type == QWebEnginePage.NavigationType.NavigationTypeLinkClicked
                and url.fileName().endswith(".html")):
            page = url.fileName()[:-5]
            self.action.emit("anleitung", page + ("#" + url.fragment() if url.hasFragment() else ""))
            return False
        return super().acceptNavigationRequest(url, nav_type, is_main_frame)

    def createWindow(self, wintype):
        return None


class GuidePanel(QWidget):
    action = Signal(str, str)
    external = Signal(QUrl)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.view = QWebEngineView(self)
        page = GuidePage(self.view)
        page.action.connect(self._on_action)
        page.external.connect(self.external)
        self.view.setPage(page)
        theme.apply_to_page(page)
        theme.T.changed.connect(self._on_theme)

        bar = QHBoxLayout()
        bar.setContentsMargins(4, 4, 4, 2)
        bar.setSpacing(2)
        self.buttons: dict[str, QToolButton] = {}
        for key, text in PAGES:
            b = QToolButton()
            b.setText(text)
            b.setCheckable(True)
            b.setAutoRaise(True)
            theme.style(b, "QToolButton{padding:3px 8px;} QToolButton:checked{background:$chip_bg;"
                           "border:1px solid $chip_border;border-radius:4px;}")
            b.clicked.connect(lambda _=False, k=key: self.show_page(k))
            bar.addWidget(b)
            self.buttons[key] = b
        bar.addStretch(1)
        self.follow = QCheckBox("folgt dem Reiter")
        self.follow.setChecked(True)
        self.follow.setToolTip("Beim Wechsel des CAD-Reiters die passende Anleitung zeigen")
        bar.addWidget(self.follow)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addLayout(bar)
        lay.addWidget(self.view, 1)
        self.current = ""

    def _on_theme(self, _dark: bool):
        theme.apply_to_page(self.view.page())

    def show_page(self, key: str, anchor: str = ""):
        f = GUIDE_DIR / f"{key}.html"
        if not f.exists():
            f, key = GUIDE_DIR / "start.html", "start"
        url = QUrl.fromLocalFile(str(f))
        if anchor:
            url.setFragment(anchor)
        if key != self.current or anchor:
            self.view.load(url)
        self.current = key
        for k, b in self.buttons.items():
            b.setChecked(k == key)

    def follow_mode(self, mode_key: str):
        if self.follow.isChecked() and self.current != "fem":
            self.show_page(mode_key)

    def _on_action(self, what: str, value: str):
        if what == "anleitung":
            page, _, anchor = value.partition("#")
            if page == self.current and anchor:
                self.view.page().runJavaScript(
                    f"document.getElementById({anchor!r})?.scrollIntoView({{behavior:'smooth'}})")
                return
            self.show_page(page, anchor)
        else:
            self.action.emit(what, value)
